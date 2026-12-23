"""Appointment requests, cancellation, rescheduling and provider confirmation.

Double booking is prevented in two layers:
1. The slot is claimed with a conditional UPDATE (... WHERE status = 'available'), which is
   atomic in both PostgreSQL and SQLite: of two concurrent requests, exactly one changes the row.
2. A partial unique index allows only one active appointment per slot.
"""
import uuid
from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Header, HTTPException, Query, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import as_utc, utcnow
from app.core.deps import DB, CurrentUser
from app.models.audit import record_audit
from app.models.directory import Doctor, HospitalAdmin, VerificationStatus
from app.models.identity import Role, User, UserStatus
from app.models.scheduling import (
    ACTIVE_APPOINTMENT_STATUSES,
    Appointment,
    AppointmentSlot,
    AppointmentStatus,
    SlotStatus,
)

router = APIRouter(prefix="/appointments", tags=["appointments"])

MAX_ACTIVE_REQUESTS_PER_PATIENT = 5

# Which provider-driven status changes are allowed from each status.
PROVIDER_TRANSITIONS: dict[str, set[str]] = {
    "requested": {"confirmed", "cancelled"},
    "rescheduled": {"confirmed", "cancelled"},
    "confirmed": {"completed", "no_show", "cancelled"},
}


class BookRequest(BaseModel):
    slot_id: uuid.UUID
    reason: str | None = Field(None, max_length=500)


class RescheduleRequest(BaseModel):
    slot_id: uuid.UUID


class CancelRequest(BaseModel):
    note: str | None = Field(None, max_length=300)


class StatusChange(BaseModel):
    status: Literal["confirmed", "completed", "no_show", "cancelled"]
    note: str | None = Field(None, max_length=300)


class PartyRef(BaseModel):
    id: uuid.UUID
    name: str


class AppointmentOut(BaseModel):
    id: uuid.UUID
    status: str
    appointment_type: str
    start_at: datetime
    end_at: datetime
    reason: str | None
    status_note: str | None
    doctor: PartyRef
    doctor_specialties: list[str]
    hospital: PartyRef | None
    hospital_address: str | None
    created_at: datetime
    # Provider view only: who to expect and how to reach them.
    patient_name: str | None = None
    patient_phone: str | None = None


def to_out(a: Appointment, provider_view: bool = False) -> AppointmentOut:
    return AppointmentOut(
        id=a.id, status=a.status, appointment_type=a.appointment_type,
        start_at=as_utc(a.slot.start_at), end_at=as_utc(a.slot.end_at), reason=a.reason,
        status_note=a.status_note, doctor=PartyRef(id=a.doctor.id, name=a.doctor.user.full_name),
        doctor_specialties=[s.name for s in a.doctor.specialties],
        hospital=PartyRef(id=a.hospital.id, name=a.hospital.name) if a.hospital else None,
        hospital_address=f"{a.hospital.address}, {a.hospital.city}" if a.hospital else None,
        created_at=as_utc(a.created_at),
        patient_name=a.patient.full_name if provider_view else None,
        patient_phone=a.patient.phone if provider_view else None,
    )


# ---- Access rules ----

def _managed_hospital_ids(db: Session, user: User) -> set[uuid.UUID]:
    if not user.has_role(Role.hospital_admin):
        return set()
    return set(db.scalars(select(HospitalAdmin.hospital_id).where(HospitalAdmin.user_id == user.id)))


def _own_doctor_id(db: Session, user: User) -> uuid.UUID | None:
    if not user.has_role(Role.doctor):
        return None
    return db.scalar(select(Doctor.id).where(Doctor.user_id == user.id))


def _is_provider_for(db: Session, user: User, a: Appointment) -> bool:
    if a.doctor_id == _own_doctor_id(db, user):
        return True
    return a.hospital_id is not None and a.hospital_id in _managed_hospital_ids(db, user)


def _load(db: Session, appointment_id: uuid.UUID) -> Appointment:
    a = db.get(Appointment, appointment_id)
    if a is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Appointment not found")
    return a


def _claim_slot(db: Session, slot_id: uuid.UUID) -> AppointmentSlot:
    slot = db.get(AppointmentSlot, slot_id)
    if slot is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Slot not found")
    doctor = db.get(Doctor, slot.doctor_id)
    if doctor is None or doctor.verification_status != VerificationStatus.verified.value:
        raise HTTPException(status.HTTP_409_CONFLICT, "This doctor is not accepting appointments")
    if as_utc(slot.start_at) <= utcnow():
        raise HTTPException(status.HTTP_409_CONFLICT, "This time has already passed")
    claimed = db.execute(
        update(AppointmentSlot)
        .where(AppointmentSlot.id == slot_id, AppointmentSlot.status == SlotStatus.available.value)
        .values(status=SlotStatus.held.value)
        .execution_options(synchronize_session=False)
    ).rowcount
    if claimed != 1:
        raise HTTPException(status.HTTP_409_CONFLICT, "Sorry, this slot was just taken. Please pick another time.")
    db.refresh(slot)
    return slot


def _release_slot(db: Session, slot: AppointmentSlot) -> None:
    slot.status = SlotStatus.available.value if as_utc(slot.start_at) > utcnow() else SlotStatus.blocked.value


# ---- Patient endpoints ----

@router.post("", response_model=AppointmentOut, status_code=status.HTTP_201_CREATED)
def request_appointment(
    body: BookRequest,
    user: CurrentUser,
    db: DB,
    response: Response,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key", max_length=80)] = None,
) -> AppointmentOut:
    if not user.has_role(Role.patient) or not user.phone_verified or user.status != UserStatus.active.value:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only verified patient accounts can request appointments")

    if idempotency_key:
        prior = db.scalar(select(Appointment).where(
            Appointment.patient_id == user.id, Appointment.idempotency_key == idempotency_key))
        if prior is not None:
            if prior.slot_id != body.slot_id:
                raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Idempotency-Key was used for a different request")
            response.status_code = status.HTTP_200_OK
            return to_out(prior)

    active = db.scalars(select(Appointment.id).where(
        Appointment.patient_id == user.id, Appointment.status.in_(ACTIVE_APPOINTMENT_STATUSES),
        Appointment.slot.has(AppointmentSlot.start_at > utcnow()))).all()
    if len(active) >= MAX_ACTIVE_REQUESTS_PER_PATIENT:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS,
                            "You have several upcoming appointments. Cancel one before booking another.")

    slot = _claim_slot(db, body.slot_id)
    appt = Appointment(
        patient_id=user.id, doctor_id=slot.doctor_id, hospital_id=slot.hospital_id, slot_id=slot.id,
        appointment_type=slot.consultation_type, reason=body.reason, idempotency_key=idempotency_key,
        status=AppointmentStatus.requested.value,
    )
    db.add(appt)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Sorry, this slot was just taken. Please pick another time.") from None
    record_audit(db, actor_id=user.id, action="appointment.request", resource_type="appointment",
                 resource_id=appt.id, details={"slot_id": str(slot.id), "doctor_id": str(slot.doctor_id)})
    # TODO(notifications): SMS/email the doctor or hospital and the patient.
    db.commit()
    db.refresh(appt)
    return to_out(appt)


@router.get("/me", response_model=list[AppointmentOut])
def my_appointments(
    user: CurrentUser,
    db: DB,
    when: Annotated[Literal["upcoming", "past", "all"], Query()] = "all",
) -> list[AppointmentOut]:
    stmt = select(Appointment).join(Appointment.slot).where(Appointment.patient_id == user.id)
    now = utcnow()
    if when == "upcoming":
        stmt = stmt.where(AppointmentSlot.start_at >= now).order_by(AppointmentSlot.start_at)
    elif when == "past":
        stmt = stmt.where(AppointmentSlot.start_at < now).order_by(AppointmentSlot.start_at.desc())
    else:
        stmt = stmt.order_by(AppointmentSlot.start_at.desc())
    return [to_out(a) for a in db.scalars(stmt).unique()]


@router.get("/provider", response_model=list[AppointmentOut])
def provider_appointments(
    user: CurrentUser,
    db: DB,
    status_filter: Annotated[str | None, Query(alias="status")] = None,
) -> list[AppointmentOut]:
    """Appointments for the signed-in doctor and for any hospital this user administers."""
    doctor_id = _own_doctor_id(db, user)
    hospital_ids = _managed_hospital_ids(db, user)
    if doctor_id is None and not hospital_ids:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Provider access only")
    conds = []
    if doctor_id:
        conds.append(Appointment.doctor_id == doctor_id)
    if hospital_ids:
        conds.append(Appointment.hospital_id.in_(hospital_ids))
    stmt = select(Appointment).join(Appointment.slot).where(or_(*conds))
    if status_filter:
        stmt = stmt.where(Appointment.status == status_filter)
    stmt = stmt.where(AppointmentSlot.start_at >= utcnow().replace(hour=0, minute=0, second=0)) \
        .order_by(AppointmentSlot.start_at)
    return [to_out(a, provider_view=True) for a in db.scalars(stmt).unique()]


@router.get("/{appointment_id}", response_model=AppointmentOut)
def get_appointment(appointment_id: uuid.UUID, user: CurrentUser, db: DB) -> AppointmentOut:
    a = _load(db, appointment_id)
    if a.patient_id == user.id:
        return to_out(a)
    if _is_provider_for(db, user, a) or user.has_role(Role.platform_admin):
        return to_out(a, provider_view=True)
    raise HTTPException(status.HTTP_404_NOT_FOUND, "Appointment not found")  # don't reveal it exists


@router.post("/{appointment_id}/cancel", response_model=AppointmentOut)
def cancel_appointment(appointment_id: uuid.UUID, body: CancelRequest, user: CurrentUser, db: DB) -> AppointmentOut:
    a = _load(db, appointment_id)
    is_patient = a.patient_id == user.id
    if not is_patient and not _is_provider_for(db, user, a):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Appointment not found")
    if a.status not in ACTIVE_APPOINTMENT_STATUSES:
        raise HTTPException(status.HTTP_409_CONFLICT, f"An appointment that is {a.status} cannot be cancelled")
    a.status = AppointmentStatus.cancelled.value
    a.status_note = body.note
    _release_slot(db, a.slot)
    record_audit(db, actor_id=user.id, action="appointment.cancel", resource_type="appointment", resource_id=a.id,
                 details={"by": "patient" if is_patient else "provider"})
    db.commit()
    return to_out(a, provider_view=not is_patient)


@router.post("/{appointment_id}/reschedule", response_model=AppointmentOut)
def reschedule_appointment(appointment_id: uuid.UUID, body: RescheduleRequest, user: CurrentUser, db: DB) -> AppointmentOut:
    a = _load(db, appointment_id)
    if a.patient_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Appointment not found")
    if a.status not in ACTIVE_APPOINTMENT_STATUSES:
        raise HTTPException(status.HTTP_409_CONFLICT, f"An appointment that is {a.status} cannot be rescheduled")
    new_slot = _claim_slot(db, body.slot_id)
    if new_slot.doctor_id != a.doctor_id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Pick a new time with the same doctor, or book a new appointment")
    _release_slot(db, a.slot)
    old_slot_id = a.slot_id
    a.slot_id, a.hospital_id, a.appointment_type = new_slot.id, new_slot.hospital_id, new_slot.consultation_type
    a.status = AppointmentStatus.rescheduled.value  # needs provider confirmation again
    record_audit(db, actor_id=user.id, action="appointment.reschedule", resource_type="appointment", resource_id=a.id,
                 details={"from_slot": str(old_slot_id), "to_slot": str(new_slot.id)})
    db.commit()
    db.expire(a)
    return to_out(_load(db, appointment_id))


@router.post("/{appointment_id}/status", response_model=AppointmentOut)
def change_status(appointment_id: uuid.UUID, body: StatusChange, user: CurrentUser, db: DB) -> AppointmentOut:
    a = _load(db, appointment_id)
    if not _is_provider_for(db, user, a):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Appointment not found")
    if body.status not in PROVIDER_TRANSITIONS.get(a.status, set()):
        raise HTTPException(status.HTTP_409_CONFLICT, f"Cannot change an appointment from {a.status} to {body.status}")
    if body.status in {"completed", "no_show"} and as_utc(a.slot.start_at) > utcnow():
        raise HTTPException(status.HTTP_409_CONFLICT, "This appointment has not started yet")
    previous = a.status
    a.status = body.status
    a.status_note = body.note
    if body.status == "confirmed":
        a.slot.status = SlotStatus.booked.value
    elif body.status == "cancelled":
        _release_slot(db, a.slot)
    record_audit(db, actor_id=user.id, action=f"appointment.{body.status}", resource_type="appointment",
                 resource_id=a.id, details={"from": previous})
    # TODO(notifications): tell the patient.
    db.commit()
    return to_out(a, provider_view=True)
