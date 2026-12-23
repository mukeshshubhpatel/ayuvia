import uuid

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select

from app.core.deps import DB
from app.models.directory import Specialty

router = APIRouter(prefix="/specialties", tags=["specialties"])


class SpecialtyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    slug: str
    name: str
    name_hi: str | None
    description: str | None
    icon: str | None


@router.get("", response_model=list[SpecialtyOut])
def list_specialties(db: DB) -> list[Specialty]:
    return list(db.scalars(select(Specialty).order_by(Specialty.name)))
