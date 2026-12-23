"""Doctor discovery (public) and the doctor's own profile, application and slots."""
import uuid
from datetime import UTC, date, datetime, time, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import exists, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import as_utc, utcnow
from app.core.deps import DB, CurrentUser
from app.core.pagination import Page, PageParams, page_params, paginate
from app.models.audit import record_audit
from app.models.directory import (
    Doctor,
    DoctorHospital,
    DoctorLanguage,
    DoctorSpecialty,
    Specialty,
    VerificationStatus,
)
from app.models.identity import Role, User, UserRole
from app.models.scheduling import AppointmentSlot, SlotStatus
from app.modules.doctors.schemas import (
    DoctorApplication,
    DoctorCard,
    DoctorDetail,
    HospitalRef,
    SlotCreate,
    SlotOut,
)
from app.modules.specialties.router import SpecialtyOut

router = APIRouter(prefix="/doctors", tags=["doctors"])

IST_OFFSET = timedelta(hours=5, minutes=30)


def _hospitals(doc: Doctor) -> list[HospitalRef]:
    return [
        HospitalRef(id=a.hospital.id, name=a.hospital.name, city=a.hospital.city, department=a.department)
        for a in doc.affiliations
        if a.affiliation_status == "active" and a.hospital.verification_status == VerificationStatus.verified.value
    ]


def to_card(doc: Doctor, next_at: datetime | None = None) -> DoctorCard:
    return DoctorCard(
        id=doc.id, full_name=doc.user.full_name, qualification=doc.qualification,
        experience_years=doc.experience_years, city=doc.city, state=doc.state,
        specialties=[SpecialtyOut.model_validate(s) for s in doc.specialties], languages=doc.languages,
        offers_in_person=doc.offers_in_person, offers_online=doc.offers_online,
        consultation_fee_inr=doc.consultation_fee_inr, hospitals=_hospitals(doc),
        verification_status=doc.verification_status, next_available_at=as_utc(next_at),
    )


def to_detail(doc: Doctor, next_at: datetime | None = None) -> DoctorDetail:
    return DoctorDetail(
        **to_card(doc, next_at).model_dump(), bio=doc.bio, registration_council=doc.registration_council,
        registration_number=doc.registration_number, verified_at=as_utc(doc.verified_at),
    )


def next_available(db: Session, doctor_ids: list[uuid.UUID]) -> dict[uuid.UUID, datetime]:
    if not doctor_ids:
        return {}
    rows = db.execute(
        select(AppointmentSlot.doctor_id, func.min(AppointmentSlot.start_at))
        .where(AppointmentSlot.doctor_id.in_(doctor_ids), AppointmentSlot.status == SlotStatus.available.value,
               AppointmentSlot.start_at > utcnow())
        .group_by(AppointmentSlot.doctor_id)
    )
    return dict(rows.all())


def ist_day_bounds(day: date) -> tuple[datetime, datetime]:
    """A calendar day in India, as a UTC range."""
    start = datetime.combine(day, time.min, tzinfo=UTC) - IST_OFFSET
    return start, start + timedelta(days=1)


@router.get("", response_model=Page[DoctorCard])
def search_doctors(
    db: DB,
    params: Annotated[PageParams, Depends(page_params)],
    q: Annotated[str | None, Query(max_length=100, description="Doctor name or qualification")] = None,
    specialty: Annotated[str | None, Query(description="Specialty slug")] = None,
    city: Annotated[str | None, Query(max_length=100)] = None,
    hospital_id: uuid.UUID | None = None,
    consultation_type: Annotated[str | None, Query(pattern="^(in_person|online)$")] = None,
    language: Annotated[str | None, Query(max_length=10)] = None,
    available_on: date | None = None,
) -> Page[DoctorCard]:
    stmt = (select(Doctor).join(User, Doctor.user_id == User.id)
            .where(Doctor.verification_status == VerificationStatus.verified.value,
                   User.status == "active"))
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(or_(User.full_name.ilike(like), Doctor.qualification.ilike(like)))
    if specialty:
        stmt = stmt.where(exists().where(
            DoctorSpecialty.doctor_id == Doctor.id, DoctorSpecialty.specialty_id == Specialty.id,
            Specialty.slug == specialty))
    if city:
        stmt = stmt.where(Doctor.city.ilike(city.strip()))
    if hospital_id:
        stmt = stmt.where(exists().where(
            DoctorHospital.doctor_id == Doctor.id, DoctorHospital.hospital_id == hospital_id,
            DoctorHospital.affiliation_status == "active"))
    if consultation_type == "online":
        stmt = stmt.where(Doctor.offers_online.is_(True))
    elif consultation_type == "in_person":
        stmt = stmt.where(Doctor.offers_in_person.is_(True))
    if language:
        stmt = stmt.where(exists().where(DoctorLanguage.doctor_id == Doctor.id,
                                         DoctorLanguage.language == language.lower()))
    if available_on:
        start, end = ist_day_bounds(available_on)
        stmt = stmt.where(exists().where(
            AppointmentSlot.doctor_id == Doctor.id, AppointmentSlot.status == SlotStatus.available.value,
            AppointmentSlot.start_at >= max(start, utcnow()), AppointmentSlot.start_at < end))
    stmt = stmt.order_by(Doctor.experience_years.desc().nulls_last(), User.full_name)

    docs, total = paginate(db, stmt, params)
    nxt = next_available(db, [d.id for d in docs])
    return Page(items=[to_card(d, nxt.get(d.id)) for d in docs], total=total,
                page=params.page, page_size=params.page_size)


# ---- The signed-in doctor's own records (declared before /{doctor_id}) ----

def _my_doctor(db: Session, user: User) -> Doctor:
    doc = db.scalar(select(Doctor).where(Doctor.user_id == user.id))
    if doc is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No doctor profile for this account")
    return doc


@router.post("/apply", response_model=DoctorDetail, status_code=status.HTTP_201_CREATED)
def apply_as_doctor(body: DoctorApplication, user: CurrentUser, db: DB) -> DoctorDetail:
    """Submit a doctor profile. It stays hidden from search until an administrator verifies it."""
    if db.scalar(select(Doctor).where(Doctor.user_id == user.id)):
        raise HTTPException(status.HTTP_409_CONFLICT, "You already have a doctor profile")
    specs = list(db.scalars(select(Specialty).where(Specialty.id.in_(body.specialty_ids))))
    if len(specs) != len(set(body.specialty_ids)):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Unknown specialty")
    doc = Doctor(
        user_id=user.id, **body.model_dump(exclude={"specialty_ids", "languages"}),
        verification_status=VerificationStatus.pending.value,
    )
    doc.specialties = specs
    doc.language_rows = [DoctorLanguage(language=l) for l in body.languages]
    db.add(doc)
    if not user.has_role(Role.doctor):
        db.add(UserRole(user_id=user.id, role=Role.doctor.value))
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT,
                            "This registration number is already on file for that council. Contact support.") from None
    record_audit(db, actor_id=user.id, action="doctor.apply", resource_type="doctor", resource_id=doc.id)
    db.commit()
    db.refresh(doc)
    return to_detail(doc)


@router.get("/me", response_model=DoctorDetail)
def my_doctor_profile(user: CurrentUser, db: DB) -> DoctorDetail:
    doc = _my_doctor(db, user)
    return to_detail(doc, next_available(db, [doc.id]).get(doc.id))


@router.get("/me/slots", response_model=list[SlotOut])
def my_slots(user: CurrentUser, db: DB, days: Annotated[int, Query(ge=1, le=60)] = 14) -> list[SlotOut]:
    doc = _my_doctor(db, user)
    rows = db.scalars(select(AppointmentSlot).where(
        AppointmentSlot.doctor_id == doc.id, AppointmentSlot.start_at >= utcnow() - timedelta(days=1),
        AppointmentSlot.start_at < utcnow() + timedelta(days=days)).order_by(AppointmentSlot.start_at))
    return [_slot_out(s) for s in rows]


@router.post("/me/slots", response_model=list[SlotOut], status_code=status.HTTP_201_CREATED)
def create_slots(body: SlotCreate, user: CurrentUser, db: DB) -> list[SlotOut]:
    doc = _my_doctor(db, user)
    if doc.verification_status != VerificationStatus.verified.value:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Your profile must be verified before you publish slots")
    start = as_utc(body.start_at)
    if start is None or start <= utcnow():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Slots must start in the future")
    if body.hospital_id and not any(a.hospital_id == body.hospital_id and a.affiliation_status == "active"
                                    for a in doc.affiliations):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You are not affiliated with that hospital")
    step = timedelta(minutes=body.duration_minutes)
    new_end = start + step * body.count
    clash = db.scalar(select(AppointmentSlot.id).where(
        AppointmentSlot.doctor_id == doc.id, AppointmentSlot.start_at < new_end, AppointmentSlot.end_at > start))
    if clash:
        raise HTTPException(status.HTTP_409_CONFLICT, "These times overlap slots you already have")
    slots = [AppointmentSlot(doctor_id=doc.id, hospital_id=body.hospital_id, start_at=start + step * i,
                             end_at=start + step * (i + 1), consultation_type=body.consultation_type)
             for i in range(body.count)]
    db.add_all(slots)
    record_audit(db, actor_id=user.id, action="slots.create", resource_type="doctor", resource_id=doc.id,
                 details={"count": body.count})
    db.commit()
    return [_slot_out(s) for s in slots]


def _slot_out(s: AppointmentSlot) -> SlotOut:
    return SlotOut(id=s.id, start_at=as_utc(s.start_at), end_at=as_utc(s.end_at),
                   consultation_type=s.consultation_type, hospital_id=s.hospital_id, status=s.status)


# ---- Public profile ----

def _public_doctor(db: Session, doctor_id: uuid.UUID) -> Doctor:
    doc = db.get(Doctor, doctor_id)
    if doc is None or doc.verification_status != VerificationStatus.verified.value or doc.user.status != "active":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Doctor not found")
    return doc


@router.get("/{doctor_id}", response_model=DoctorDetail)
def get_doctor(doctor_id: uuid.UUID, db: DB) -> DoctorDetail:
    doc = _public_doctor(db, doctor_id)
    return to_detail(doc, next_available(db, [doc.id]).get(doc.id))


@router.get("/{doctor_id}/slots", response_model=list[SlotOut])
def available_slots(
    doctor_id: uuid.UUID,
    db: DB,
    from_date: date | None = None,
    days: Annotated[int, Query(ge=1, le=30)] = 7,
    consultation_type: Annotated[str | None, Query(pattern="^(in_person|online)$")] = None,
) -> list[SlotOut]:
    _public_doctor(db, doctor_id)
    start = ist_day_bounds(from_date)[0] if from_date else utcnow()
    start = max(start, utcnow())
    stmt = select(AppointmentSlot).where(
        AppointmentSlot.doctor_id == doctor_id, AppointmentSlot.status == SlotStatus.available.value,
        AppointmentSlot.start_at >= start, AppointmentSlot.start_at < start + timedelta(days=days))
    if consultation_type:
        stmt = stmt.where(AppointmentSlot.consultation_type == consultation_type)
    return [_slot_out(s) for s in db.scalars(stmt.order_by(AppointmentSlot.start_at))]
