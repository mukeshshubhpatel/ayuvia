import uuid
from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.modules.specialties.router import SpecialtyOut


class HospitalRef(BaseModel):
    id: uuid.UUID
    name: str
    city: str
    department: str | None = None


class DoctorCard(BaseModel):
    id: uuid.UUID
    full_name: str
    qualification: str
    experience_years: int | None
    city: str | None
    state: str | None
    specialties: list[SpecialtyOut]
    languages: list[str]
    offers_in_person: bool
    offers_online: bool
    consultation_fee_inr: int | None
    hospitals: list[HospitalRef]
    verification_status: str
    next_available_at: datetime | None = None


class DoctorDetail(DoctorCard):
    bio: str | None
    registration_council: str
    # Shown so patients can check it themselves with the council. The verified
    # badge comes from our review, not from the number being present.
    registration_number: str
    verified_at: datetime | None


class SlotOut(BaseModel):
    id: uuid.UUID
    start_at: datetime
    end_at: datetime
    consultation_type: str
    hospital_id: uuid.UUID | None
    status: str


class DoctorApplication(BaseModel):
    registration_number: str = Field(min_length=3, max_length=100)
    registration_council: str = Field(min_length=3, max_length=150)
    qualification: str = Field(min_length=2, max_length=500)
    experience_years: int | None = Field(None, ge=0, le=70)
    bio: str | None = Field(None, max_length=2000)
    city: str | None = Field(None, max_length=100)
    state: str | None = Field(None, max_length=100)
    specialty_ids: list[uuid.UUID] = Field(min_length=1, max_length=5)
    languages: list[str] = Field(default_factory=lambda: ["en"], max_length=10)
    offers_in_person: bool = True
    offers_online: bool = False
    consultation_fee_inr: int | None = Field(None, ge=0, le=100000)

    @field_validator("registration_number")
    @classmethod
    def _reg(cls, v: str) -> str:
        return v.strip().upper()

    @field_validator("languages")
    @classmethod
    def _langs(cls, v: list[str]) -> list[str]:
        return sorted({l.strip().lower()[:10] for l in v if l.strip()})


class SlotCreate(BaseModel):
    start_at: datetime
    duration_minutes: int = Field(15, ge=5, le=120)
    count: int = Field(1, ge=1, le=48, description="Create this many back-to-back slots")
    consultation_type: str = Field("in_person", pattern="^(in_person|online)$")
    hospital_id: uuid.UUID | None = None
