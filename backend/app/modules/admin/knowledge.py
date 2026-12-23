"""Clinical review of the knowledge base: publish drafts, verify brands, track review due dates."""
import uuid
from datetime import date, timedelta
from typing import Literal

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select

from app.core.database import utcnow
from app.core.deps import DB, ReviewerUser
from app.knowledge.loader import REVIEW_INTERVAL, condition_problems, drug_problems
from app.models.audit import record_audit
from app.models.knowledge import Condition, Drug, DrugBrand, DrugInteraction

router = APIRouter(prefix="/admin/knowledge", tags=["admin: knowledge base"])


class QueueItem(BaseModel):
    kind: Literal["condition", "medicine"]
    slug: str
    name: str
    status: str
    source: str | None
    problems: list[str]


class BrandItem(BaseModel):
    id: uuid.UUID
    brand_name: str
    strength: str
    dosage_form: str
    manufacturer: str | None
    ingredients: list[str]
    source: str | None


class Summary(BaseModel):
    conditions_by_status: dict[str, int]
    medicines_by_status: dict[str, int]
    interactions_by_status: dict[str, int]
    brands_by_status: dict[str, int]
    review_due_within_30_days: int


class Decision(BaseModel):
    action: Literal["publish", "unpublish"]
    note: str | None = Field(None, max_length=1000)


class BrandDecision(BaseModel):
    status: Literal["verified", "withdrawn", "unverified"]
    # What was checked, e.g. "Label photo and CDSCO approval list, 2026-12-22". Required.
    evidence: str = Field(min_length=10, max_length=1000)


def _counts(db, column) -> dict[str, int]:
    return dict(db.execute(select(column, func.count()).group_by(column)).all())


def _name(obj) -> str:
    if isinstance(obj, Condition):
        en = next((t for t in obj.texts if t.language == "en"), None)
        return en.name if en else obj.slug
    return obj.generic_name


@router.get("/summary", response_model=Summary)
def summary(db: DB, _: ReviewerUser) -> Summary:
    soon = date.today() + timedelta(days=30)
    due = sum(db.scalar(select(func.count()).select_from(m).where(m.review_status == "published", m.next_review_due <= soon)) or 0
              for m in (Condition, Drug))
    return Summary(conditions_by_status=_counts(db, Condition.review_status), medicines_by_status=_counts(db, Drug.review_status),
                   interactions_by_status=_counts(db, DrugInteraction.review_status),
                   brands_by_status=_counts(db, DrugBrand.status), review_due_within_30_days=due)


@router.get("/queue", response_model=list[QueueItem])
def queue(db: DB, _: ReviewerUser) -> list[QueueItem]:
    items: list[QueueItem] = []
    for model, kind, problems in ((Condition, "condition", condition_problems), (Drug, "medicine", drug_problems)):
        for obj in db.scalars(select(model).where(model.review_status.in_(("draft", "in_review"))).limit(200)).unique():
            items.append(QueueItem(kind=kind, slug=obj.slug, name=_name(obj), status=obj.review_status, source=obj.source,
                                   problems=problems(obj)))
    return items


@router.get("/review-due", response_model=list[QueueItem])
def review_due(db: DB, _: ReviewerUser, within_days: int = 30) -> list[QueueItem]:
    cutoff = date.today() + timedelta(days=max(0, min(within_days, 365)))
    items = []
    for model, kind in ((Condition, "condition"), (Drug, "medicine")):
        for obj in db.scalars(select(model).where(model.review_status == "published", model.next_review_due <= cutoff)
                              .order_by(model.next_review_due).limit(200)).unique():
            items.append(QueueItem(kind=kind, slug=obj.slug, name=_name(obj), status=f"due {obj.next_review_due}",
                                   source=obj.source, problems=[]))
    return items


def _decide(db, user, obj, kind: str, body: Decision, problems) -> dict:
    if body.action == "publish":
        issues = problems(obj)
        if issues:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, {"message": "Cannot publish yet", "problems": issues})
        now = utcnow()
        obj.review_status, obj.reviewer_id, obj.reviewed_at = "published", user.id, now
        obj.published_at = obj.published_at or now
        obj.next_review_due = (now + REVIEW_INTERVAL).date()
    else:
        obj.review_status, obj.published_at = "draft", None
    record_audit(db, actor_id=user.id, action=f"knowledge.{kind}.{body.action}", resource_type=kind, resource_id=obj.id,
                 details={"slug": obj.slug, "note": body.note})
    db.commit()
    return {"slug": obj.slug, "status": obj.review_status}


@router.post("/conditions/{slug}")
def decide_condition(slug: str, body: Decision, db: DB, user: ReviewerUser) -> dict:
    c = db.scalar(select(Condition).where(Condition.slug == slug))
    if c is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Condition not found")
    return _decide(db, user, c, "condition", body, condition_problems)


@router.post("/medicines/{slug}")
def decide_medicine(slug: str, body: Decision, db: DB, user: ReviewerUser) -> dict:
    d = db.scalar(select(Drug).where(Drug.slug == slug))
    if d is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Medicine not found")
    return _decide(db, user, d, "medicine", body, drug_problems)


@router.get("/brands", response_model=list[BrandItem])
def brands(db: DB, _: ReviewerUser, status_: Literal["unverified", "verified", "withdrawn"] = "unverified") -> list[BrandItem]:
    rows = db.scalars(select(DrugBrand).where(DrugBrand.status == status_).order_by(DrugBrand.brand_name).limit(200)).unique()
    return [BrandItem(id=b.id, brand_name=b.brand_name, strength=b.strength, dosage_form=b.dosage_form,
                      manufacturer=b.manufacturer, ingredients=[i.drug.generic_name for i in b.ingredients], source=b.source)
            for b in rows]


@router.post("/brands/{brand_id}")
def decide_brand(brand_id: uuid.UUID, body: BrandDecision, db: DB, user: ReviewerUser) -> dict:
    b = db.get(DrugBrand, brand_id)
    if b is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Brand not found")
    b.status = body.status
    b.verified_by_id, b.verified_at = (user.id, utcnow()) if body.status == "verified" else (None, None)
    record_audit(db, actor_id=user.id, action=f"knowledge.brand.{body.status}", resource_type="drug_brand",
                 resource_id=b.id, details={"brand": b.brand_name, "evidence": body.evidence})
    db.commit()
    return {"id": str(b.id), "status": b.status}
