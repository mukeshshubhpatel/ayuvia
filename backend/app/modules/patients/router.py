"""Patient profile, consent and account-deletion requests."""
from datetime import date
from typing import Literal

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.core.deps import DB, CurrentUser
from app.models.audit import record_audit
from app.models.identity import ConsentRecord, PatientProfile, UserStatus
from app.modules.auth.schemas import UserOut
from app.modules.auth.service import user_out

router = APIRouter(prefix="/patients", tags=["patients"])


class EmergencyContact(BaseModel):
    name: str = Field(max_length=150)
    phone: str = Field(max_length=20)
    relation: str | None = Field(None, max_length=50)


class ProfileOut(BaseModel):
    user: UserOut
    date_of_birth: date | None
    gender: str | None
    city: str | None
    state: str | None
    emergency_contact: EmergencyContact | None


class ProfileUpdate(BaseModel):
    full_name: str | None = Field(None, min_length=2, max_length=150)
    preferred_language: Literal["en", "hi"] | None = None
    date_of_birth: date | None = None
    gender: str | None = Field(None, max_length=30)
    city: str | None = Field(None, max_length=100)
    state: str | None = Field(None, max_length=100)
    emergency_contact: EmergencyContact | None = None


class ConsentIn(BaseModel):
    purpose: Literal["terms_and_privacy", "health_records_storage", "appointment_reminders", "health_tips"]
    status: Literal["granted", "withdrawn"]
    version: str = Field("2026-12", max_length=20)


class ConsentOut(ConsentIn):
    recorded_at: str


def _profile(db, user) -> PatientProfile:
    profile = db.get(PatientProfile, user.id)
    if profile is None:
        profile = PatientProfile(user_id=user.id)
        db.add(profile)
        db.flush()
    return profile


def _out(user, p: PatientProfile) -> ProfileOut:
    return ProfileOut(
        user=user_out(user), date_of_birth=p.date_of_birth, gender=p.gender, city=p.city, state=p.state,
        emergency_contact=EmergencyContact(**p.emergency_contact) if p.emergency_contact else None,
    )


@router.get("/me", response_model=ProfileOut)
def get_me(user: CurrentUser, db: DB) -> ProfileOut:
    p = _profile(db, user)
    db.commit()
    return _out(user, p)


@router.patch("/me", response_model=ProfileOut)
def update_me(body: ProfileUpdate, user: CurrentUser, db: DB) -> ProfileOut:
    p = _profile(db, user)
    data = body.model_dump(exclude_unset=True)
    for field in ("full_name", "preferred_language"):
        if data.get(field) is not None:
            setattr(user, field, data.pop(field))
    for field, value in data.items():
        setattr(p, field, value)
    # Field names only, never the values.
    record_audit(db, actor_id=user.id, action="patient.profile_update", resource_type="patient_profile",
                 resource_id=user.id, details={"fields": sorted(body.model_fields_set)})
    db.commit()
    return _out(user, p)


@router.get("/me/consents", response_model=list[ConsentOut])
def list_consents(user: CurrentUser, db: DB) -> list[ConsentOut]:
    rows = db.scalars(select(ConsentRecord).where(ConsentRecord.user_id == user.id)
                      .order_by(ConsentRecord.recorded_at.desc()))
    return [ConsentOut(purpose=r.purpose, status=r.status, version=r.version, recorded_at=r.recorded_at.isoformat())
            for r in rows]


@router.post("/me/consents", response_model=ConsentOut, status_code=status.HTTP_201_CREATED)
def record_consent(body: ConsentIn, user: CurrentUser, db: DB) -> ConsentOut:
    row = ConsentRecord(user_id=user.id, purpose=body.purpose, status=body.status, version=body.version)
    db.add(row)
    record_audit(db, actor_id=user.id, action=f"consent.{body.status}", resource_type="consent",
                 details={"purpose": body.purpose, "version": body.version})
    db.commit()
    return ConsentOut(**body.model_dump(), recorded_at=row.recorded_at.isoformat())


@router.post("/me/deletion-request", status_code=status.HTTP_202_ACCEPTED)
def request_deletion(user: CurrentUser, db: DB) -> dict:
    if user.status == UserStatus.deletion_requested.value:
        raise HTTPException(status.HTTP_409_CONFLICT, "A deletion request is already being processed")
    user.status = UserStatus.deletion_requested.value
    record_audit(db, actor_id=user.id, action="user.deletion_requested", resource_type="user", resource_id=user.id)
    db.commit()
    return {"message": "Your deletion request has been received. An administrator will process it and confirm by SMS."}
