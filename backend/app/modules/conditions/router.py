"""Disease and condition library (published, reviewed records only)."""
from datetime import date, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import func, or_, select

from app.core.database import as_utc
from app.core.deps import DB
from app.core.pagination import Page, PageParams, page_params, paginate
from app.models.directory import Specialty
from app.models.knowledge import CONDITION_TEXT_FIELDS, Condition, ConditionText

router = APIRouter(prefix="/conditions", tags=["conditions"])
Lang = Literal["en", "hi"]
LIST_FIELDS = tuple(f for f in CONDITION_TEXT_FIELDS if f not in ("name", "description"))


def localise(c: Condition, lang: str) -> tuple[str, dict, list[str]]:
    """(name, fields, fallback_fields): fields in `lang`, filled from English where missing."""
    texts = {t.language: t for t in c.texts}
    en = texts.get("en")
    mine = texts.get(lang) or en
    fields = dict(en.fields if en else {})
    fallback: list[str] = []
    if mine is not en and mine is not None:
        for f in CONDITION_TEXT_FIELDS:
            if f == "name":
                continue
            if mine.fields.get(f):
                fields[f] = mine.fields[f]
            elif fields.get(f):
                fallback.append(f)
    return (mine.name if mine else c.slug), fields, fallback


class ConditionCard(BaseModel):
    slug: str
    name: str
    alternative_names: list[str]
    summary: str | None
    body_system: str
    urgency: str
    icd10_code: str | None
    india_priority: bool
    contagious: bool


class ReferenceOut(BaseModel):
    title: str
    publisher: str
    url: str


class SymptomOut(BaseModel):
    code: str
    name: str
    key: bool


class SpecialtyOut(BaseModel):
    slug: str
    name: str
    name_hi: str | None


class ConditionDetail(ConditionCard):
    language: str
    fallback_fields: list[str]
    sections: dict[str, list[str]]
    symptom_list: list[SymptomOut]
    specialty: SpecialtyOut | None
    icd11_code: str | None
    references: list[ReferenceOut]
    reviewer_name: str | None
    reviewed_at: datetime | None
    next_review_due: date | None


class BodySystem(BaseModel):
    name: str
    count: int


def card(c: Condition, lang: str) -> ConditionCard:
    name, fields, _ = localise(c, lang)
    return ConditionCard(slug=c.slug, name=name, alternative_names=fields.get("alternative_names", []),
                         summary=fields.get("description"), body_system=c.body_system, urgency=c.urgency,
                         icd10_code=c.icd10_code, india_priority=c.india_priority, contagious=c.contagious)


def published():
    return select(Condition).where(Condition.review_status == "published")


@router.get("/body-systems", response_model=list[BodySystem])
def body_systems(db: DB) -> list[BodySystem]:
    rows = db.execute(select(Condition.body_system, func.count()).where(Condition.review_status == "published")
                      .group_by(Condition.body_system).order_by(Condition.body_system)).all()
    return [BodySystem(name=n, count=c) for n, c in rows]


@router.get("", response_model=Page[ConditionCard])
def list_conditions(
    db: DB,
    params: Annotated[PageParams, Depends(page_params)],
    lang: Lang = "en",
    q: Annotated[str | None, Query(max_length=100)] = None,
    body_system: str | None = None,
    letter: Annotated[str | None, Query(min_length=1, max_length=1)] = None,
    india_priority: bool | None = None,
) -> Page[ConditionCard]:
    stmt = published()
    if q and q.strip():
        stmt = stmt.where(Condition.search_text.ilike(f"%{q.strip().lower()}%"))
    if body_system:
        stmt = stmt.where(Condition.body_system == body_system)
    if india_priority is not None:
        stmt = stmt.where(Condition.india_priority.is_(india_priority))
    # Sort A-Z by the English name (stable for both languages).
    en_name = (select(ConditionText.name).where(ConditionText.condition_id == Condition.id, ConditionText.language == "en")
               .correlate(Condition).scalar_subquery())
    if letter:
        stmt = stmt.where(or_(en_name.ilike(f"{letter}%"), en_name.ilike(f"{letter.upper()}%")))
    rows, total = paginate(db, stmt.order_by(en_name), params)
    return Page(items=[card(c, lang) for c in rows], total=total, page=params.page, page_size=params.page_size)


@router.get("/{slug}", response_model=ConditionDetail)
def get_condition(slug: str, db: DB, lang: Lang = "en") -> ConditionDetail:
    c = db.scalar(published().where(Condition.slug == slug))
    if c is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Condition not found")
    name, fields, fallback = localise(c, lang)
    spec = db.scalar(select(Specialty).where(Specialty.slug == c.specialty_slug)) if c.specialty_slug else None
    links = sorted(c.symptom_links, key=lambda l: (not l.is_key, -l.weight))
    return ConditionDetail(
        **card(c, lang).model_dump(),
        language=lang if any(t.language == lang for t in c.texts) else "en",
        fallback_fields=fallback,
        sections={f: fields.get(f, []) for f in LIST_FIELDS if f != "alternative_names" and fields.get(f)},
        symptom_list=[SymptomOut(code=l.symptom.code, name=(l.symptom.name_hi if lang == "hi" and l.symptom.name_hi
                                                            else l.symptom.name_en), key=l.is_key)
                      for l in links if not l.is_warning],
        specialty=SpecialtyOut(slug=spec.slug, name=spec.name, name_hi=spec.name_hi) if spec else None,
        icd11_code=c.icd11_code,
        references=[ReferenceOut(title=r.title, publisher=r.publisher, url=r.url) for r in c.references],
        reviewer_name=c.reviewer.full_name if c.reviewer else None,
        reviewed_at=as_utc(c.reviewed_at), next_review_due=c.next_review_due,
    )
