"""Specialties, doctors and hospitals (the public healthcare directory)."""
import enum
import uuid
from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, Timestamps, UUIDPk
from app.models.identity import User


class VerificationStatus(str, enum.Enum):
    pending = "pending"
    verified = "verified"
    rejected = "rejected"
    suspended = "suspended"


class Specialty(UUIDPk, Base):
    __tablename__ = "specialties"

    slug: Mapped[str] = mapped_column(String(80), unique=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    name_hi: Mapped[str | None] = mapped_column(String(120))
    description: Mapped[str | None] = mapped_column(Text)
    icon: Mapped[str | None] = mapped_column(String(40))


class DoctorSpecialty(Base):
    __tablename__ = "doctor_specialties"

    doctor_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("doctors.id", ondelete="CASCADE"), primary_key=True)
    specialty_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("specialties.id", ondelete="CASCADE"), primary_key=True)


class DoctorLanguage(Base):
    __tablename__ = "doctor_languages"

    doctor_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("doctors.id", ondelete="CASCADE"), primary_key=True)
    language: Mapped[str] = mapped_column(String(10), primary_key=True)  # ISO 639-1: en, hi, mr, ta...


class Doctor(UUIDPk, Timestamps, Base):
    __tablename__ = "doctors"
    # The same registration number may exist in different state councils, but not twice in one.
    __table_args__ = (UniqueConstraint("registration_council", "registration_number", name="uq_doctor_registration"),)

    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id"), unique=True)
    registration_number: Mapped[str] = mapped_column(String(100))
    registration_council: Mapped[str] = mapped_column(String(150))
    qualification: Mapped[str] = mapped_column(Text)
    experience_years: Mapped[int | None] = mapped_column(Integer)
    bio: Mapped[str | None] = mapped_column(Text)
    city: Mapped[str | None] = mapped_column(String(100), index=True)
    state: Mapped[str | None] = mapped_column(String(100))
    offers_in_person: Mapped[bool] = mapped_column(Boolean, default=True)
    offers_online: Mapped[bool] = mapped_column(Boolean, default=False)
    consultation_fee_inr: Mapped[int | None] = mapped_column(Integer)

    verification_status: Mapped[str] = mapped_column(String(30), default=VerificationStatus.pending.value, index=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    verified_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"))
    # What the reviewer checked, e.g. "NMC IMR lookup 2026-12-20, ref #..." -- never the document itself.
    verification_evidence: Mapped[str | None] = mapped_column(Text)
    verification_notes: Mapped[str | None] = mapped_column(Text)

    user: Mapped[User] = relationship(foreign_keys=[user_id], lazy="joined")
    specialties: Mapped[list[Specialty]] = relationship(secondary="doctor_specialties", lazy="selectin")
    language_rows: Mapped[list[DoctorLanguage]] = relationship(cascade="all, delete-orphan", lazy="selectin")
    affiliations: Mapped[list["DoctorHospital"]] = relationship(back_populates="doctor", lazy="selectin")

    @property
    def languages(self) -> list[str]:
        return sorted(l.language for l in self.language_rows)


class Hospital(UUIDPk, Timestamps, Base):
    __tablename__ = "hospitals"

    name: Mapped[str] = mapped_column(String(200), index=True)
    hospital_type: Mapped[str | None] = mapped_column(String(50))  # multispecialty, clinic, government, ...
    description: Mapped[str | None] = mapped_column(Text)
    address: Mapped[str] = mapped_column(Text)
    city: Mapped[str] = mapped_column(String(100), index=True)
    state: Mapped[str] = mapped_column(String(100), index=True)
    postal_code: Mapped[str | None] = mapped_column(String(10))
    phone: Mapped[str | None] = mapped_column(String(20))
    email: Mapped[str | None] = mapped_column(String(255))
    latitude: Mapped[float | None]
    longitude: Mapped[float | None]
    facilities: Mapped[list | None] = mapped_column(JSON)  # ["emergency", "icu", "laboratory", ...]
    has_emergency: Mapped[bool] = mapped_column(Boolean, default=False)

    verification_status: Mapped[str] = mapped_column(String(30), default=VerificationStatus.pending.value, index=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    verified_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"))
    verification_evidence: Mapped[str | None] = mapped_column(Text)

    departments: Mapped[list[Specialty]] = relationship(secondary="hospital_departments", lazy="selectin")


class HospitalDepartment(Base):
    __tablename__ = "hospital_departments"

    hospital_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("hospitals.id", ondelete="CASCADE"), primary_key=True)
    specialty_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("specialties.id", ondelete="CASCADE"), primary_key=True)


class DoctorHospital(UUIDPk, Base):
    __tablename__ = "doctor_hospitals"
    __table_args__ = (UniqueConstraint("doctor_id", "hospital_id"),)

    doctor_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("doctors.id", ondelete="CASCADE"), index=True)
    hospital_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("hospitals.id", ondelete="CASCADE"), index=True)
    department: Mapped[str | None] = mapped_column(String(150))
    affiliation_status: Mapped[str] = mapped_column(String(30), default="pending")  # pending | active | ended

    doctor: Mapped[Doctor] = relationship(back_populates="affiliations")
    hospital: Mapped[Hospital] = relationship(lazy="joined")


class HospitalAdmin(Base):
    """Tenant boundary: a hospital_admin user may only act on hospitals listed here."""

    __tablename__ = "hospital_admins"

    hospital_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("hospitals.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
