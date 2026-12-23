"""Appointment slots and appointment requests."""
import enum
import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Text, UniqueConstraint, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, Timestamps, UUIDPk
from app.models.directory import Doctor, Hospital
from app.models.identity import User


class SlotStatus(str, enum.Enum):
    available = "available"
    held = "held"        # an appointment request is waiting for confirmation
    booked = "booked"    # confirmed
    blocked = "blocked"  # doctor made it unavailable


class AppointmentStatus(str, enum.Enum):
    requested = "requested"
    confirmed = "confirmed"
    rescheduled = "rescheduled"
    completed = "completed"
    cancelled = "cancelled"
    no_show = "no_show"


ACTIVE_APPOINTMENT_STATUSES = ("requested", "confirmed", "rescheduled")


class ConsultationType(str, enum.Enum):
    in_person = "in_person"
    online = "online"


class AppointmentSlot(UUIDPk, Base):
    __tablename__ = "appointment_slots"
    __table_args__ = (
        CheckConstraint("end_at > start_at", name="ck_slot_time_order"),
        UniqueConstraint("doctor_id", "start_at", name="uq_slot_doctor_start"),
        Index("ix_slots_start_status", "start_at", "status"),
        # On PostgreSQL the initial migration also adds an exclusion constraint that
        # rejects any overlapping time ranges for the same doctor.
    )

    doctor_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("doctors.id", ondelete="CASCADE"), index=True)
    hospital_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("hospitals.id"))
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    consultation_type: Mapped[str] = mapped_column(String(20), default=ConsultationType.in_person.value)
    status: Mapped[str] = mapped_column(String(20), default=SlotStatus.available.value)


class Appointment(UUIDPk, Timestamps, Base):
    __tablename__ = "appointments"
    __table_args__ = (
        # A retried request from a flaky mobile connection returns the original booking.
        UniqueConstraint("patient_id", "idempotency_key", name="uq_appointment_idempotency"),
        # Second line of defence against double booking: one active appointment per slot.
        Index(
            "uq_active_appointment_per_slot",
            "slot_id",
            unique=True,
            sqlite_where=text("status IN ('requested','confirmed','rescheduled')"),
            postgresql_where=text("status IN ('requested','confirmed','rescheduled')"),
        ),
        Index("ix_appointments_patient_created", "patient_id", "created_at"),
        Index("ix_appointments_doctor_created", "doctor_id", "created_at"),
    )

    patient_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id"))
    doctor_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("doctors.id"))
    hospital_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("hospitals.id"))
    slot_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("appointment_slots.id"))
    appointment_type: Mapped[str] = mapped_column(String(20))
    reason: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), default=AppointmentStatus.requested.value)
    status_note: Mapped[str | None] = mapped_column(Text)
    idempotency_key: Mapped[str | None] = mapped_column(String(80))

    patient: Mapped[User] = relationship(lazy="joined")
    doctor: Mapped[Doctor] = relationship(lazy="joined")
    hospital: Mapped[Hospital | None] = relationship(lazy="joined")
    slot: Mapped[AppointmentSlot] = relationship(lazy="joined")
