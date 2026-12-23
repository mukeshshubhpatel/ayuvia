"""Users, roles, OTPs, consent and patient profiles."""
import enum
import uuid
from datetime import date, datetime

from sqlalchemy import JSON, Boolean, Date, DateTime, ForeignKey, Integer, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, Timestamps, UUIDPk, utcnow


class Role(str, enum.Enum):
    patient = "patient"
    doctor = "doctor"
    hospital_admin = "hospital_admin"
    platform_admin = "platform_admin"
    content_reviewer = "content_reviewer"


class UserStatus(str, enum.Enum):
    active = "active"
    suspended = "suspended"
    deletion_requested = "deletion_requested"


class User(UUIDPk, Timestamps, Base):
    __tablename__ = "users"

    full_name: Mapped[str] = mapped_column(String(150))
    email: Mapped[str | None] = mapped_column(String(255), unique=True)
    phone: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    password_hash: Mapped[str | None] = mapped_column(String(255))
    preferred_language: Mapped[str] = mapped_column(String(10), default="en")
    status: Mapped[str] = mapped_column(String(30), default=UserStatus.active.value)
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    phone_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    # Bumped on logout-all / password reset / suspension, which invalidates every issued token.
    token_version: Mapped[int] = mapped_column(Integer, default=0)

    roles: Mapped[list["UserRole"]] = relationship(back_populates="user", cascade="all, delete-orphan", lazy="selectin")
    patient_profile: Mapped["PatientProfile | None"] = relationship(back_populates="user", uselist=False)

    @property
    def role_names(self) -> list[str]:
        return sorted(r.role for r in self.roles)

    def has_role(self, *roles: Role | str) -> bool:
        wanted = {r.value if isinstance(r, Role) else r for r in roles}
        return bool(wanted & set(self.role_names))


class UserRole(UUIDPk, Base):
    __tablename__ = "user_roles"
    __table_args__ = (UniqueConstraint("user_id", "role"),)

    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    role: Mapped[str] = mapped_column(String(30))

    user: Mapped[User] = relationship(back_populates="roles")


class OtpPurpose(str, enum.Enum):
    verify_phone = "verify_phone"
    reset_password = "reset_password"


class OtpCode(UUIDPk, Base):
    """Only a keyed hash of the code is stored, never the code itself."""

    __tablename__ = "otp_codes"

    phone: Mapped[str] = mapped_column(String(20), index=True)
    purpose: Mapped[str] = mapped_column(String(30))
    code_hash: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ConsentRecord(UUIDPk, Base):
    """Append-only: a withdrawal is a new row, so the history of every decision is kept."""

    __tablename__ = "consent_records"

    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    purpose: Mapped[str] = mapped_column(String(60))  # terms_and_privacy, health_records_storage, ...
    status: Mapped[str] = mapped_column(String(20))  # granted | withdrawn
    version: Mapped[str] = mapped_column(String(20))
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class PatientProfile(Timestamps, Base):
    __tablename__ = "patient_profiles"

    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    date_of_birth: Mapped[date | None] = mapped_column(Date)
    gender: Mapped[str | None] = mapped_column(String(30))
    city: Mapped[str | None] = mapped_column(String(100))
    state: Mapped[str | None] = mapped_column(String(100))
    emergency_contact: Mapped[dict | None] = mapped_column(JSON)

    user: Mapped[User] = relationship(back_populates="patient_profile")
