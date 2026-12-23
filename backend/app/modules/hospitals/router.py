"""Hospital discovery."""
import uuid
from typing import Annotated
from urllib.parse import quote_plus

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import exists, or_, select

from app.core.deps import DB
from app.core.pagination import Page, PageParams, page_params, paginate
from app.models.directory import (
    Doctor,
    DoctorHospital,
    Hospital,
    HospitalDepartment,
    Specialty,
    VerificationStatus,
)
from app.modules.doctors.router import next_available
from app.modules.doctors.router import to_card as doctor_card
from app.modules.doctors.schemas import DoctorCard
from app.modules.specialties.router import SpecialtyOut

router = APIRouter(prefix="/hospitals", tags=["hospitals"])


class HospitalCard(BaseModel):
    id: uuid.UUID
    name: str
    hospital_type: str | None
    address: str
    city: str
    state: str
    postal_code: str | None
    phone: str | None
    has_emergency: bool
    facilities: list[str]
    departments: list[SpecialtyOut]
    verification_status: str
    maps_url: str


class HospitalDetail(HospitalCard):
    description: str | None
    email: str | None
    latitude: float | None
    longitude: float | None
    doctors: list[DoctorCard]


def _maps_url(h: Hospital) -> str:
    if h.latitude is not None and h.longitude is not None:
        return f"https://www.google.com/maps/search/?api=1&query={h.latitude},{h.longitude}"
    return "https://www.google.com/maps/search/?api=1&query=" + quote_plus(f"{h.name}, {h.address}, {h.city}")


def hospital_card(h: Hospital) -> HospitalCard:
    return HospitalCard(
        id=h.id, name=h.name, hospital_type=h.hospital_type, address=h.address, city=h.city, state=h.state,
        postal_code=h.postal_code, phone=h.phone, has_emergency=h.has_emergency, facilities=h.facilities or [],
        departments=[SpecialtyOut.model_validate(s) for s in h.departments],
        verification_status=h.verification_status, maps_url=_maps_url(h),
    )


@router.get("", response_model=Page[HospitalCard])
def search_hospitals(
    db: DB,
    params: Annotated[PageParams, Depends(page_params)],
    q: Annotated[str | None, Query(max_length=100)] = None,
    city: Annotated[str | None, Query(max_length=100)] = None,
    state: Annotated[str | None, Query(max_length=100)] = None,
    hospital_type: Annotated[str | None, Query(max_length=50)] = None,
    specialty: Annotated[str | None, Query(description="Department specialty slug")] = None,
    emergency: bool | None = None,
) -> Page[HospitalCard]:
    stmt = select(Hospital).where(Hospital.verification_status == VerificationStatus.verified.value)
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(or_(Hospital.name.ilike(like), Hospital.address.ilike(like)))
    if city:
        stmt = stmt.where(Hospital.city.ilike(city.strip()))
    if state:
        stmt = stmt.where(Hospital.state.ilike(state.strip()))
    if hospital_type:
        stmt = stmt.where(Hospital.hospital_type == hospital_type)
    if specialty:
        stmt = stmt.where(exists().where(
            HospitalDepartment.hospital_id == Hospital.id, HospitalDepartment.specialty_id == Specialty.id,
            Specialty.slug == specialty))
    if emergency:
        stmt = stmt.where(Hospital.has_emergency.is_(True))
    hospitals, total = paginate(db, stmt.order_by(Hospital.name), params)
    return Page(items=[hospital_card(h) for h in hospitals], total=total, page=params.page, page_size=params.page_size)


@router.get("/{hospital_id}", response_model=HospitalDetail)
def get_hospital(hospital_id: uuid.UUID, db: DB) -> HospitalDetail:
    h = db.get(Hospital, hospital_id)
    if h is None or h.verification_status != VerificationStatus.verified.value:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Hospital not found")
    docs = list(db.scalars(
        select(Doctor).join(DoctorHospital, DoctorHospital.doctor_id == Doctor.id)
        .where(DoctorHospital.hospital_id == h.id, DoctorHospital.affiliation_status == "active",
               Doctor.verification_status == VerificationStatus.verified.value)
    ).unique())
    nxt = next_available(db, [d.id for d in docs])
    return HospitalDetail(
        **hospital_card(h).model_dump(), description=h.description, email=h.email,
        latitude=h.latitude, longitude=h.longitude, doctors=[doctor_card(d, nxt.get(d.id)) for d in docs],
    )
