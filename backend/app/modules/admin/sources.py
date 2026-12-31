"""Review what outside medication sources say: accept or dismiss records, verify codes, fetch again."""
import uuid
from collections.abc import Iterator
from datetime import date, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import func, select

from app.core.config import get_settings
from app.core.database import as_utc, utcnow
from app.core.deps import DB, ReviewerUser
from app.knowledge.enrich import FETCHABLE, NOT_FETCHED, enrich_drug, parse_sources
from app.knowledge.sources.http import SourceClient
from app.knowledge.sources.policy import REVIEWER_ONLY_KINDS, licence_held
from app.knowledge.sources.registry import SOURCES
from app.models.audit import record_audit
from app.models.knowledge import Drug
from app.models.medsources import DrugCode, DrugSourceRecord, SourceSyncRun

router = APIRouter(prefix="/admin/knowledge/sources", tags=["admin: medication sources"])


def get_source_client() -> Iterator[SourceClient]:
    client = SourceClient(openfda_api_key=get_settings().openfda_api_key)
    try:
        yield client
    finally:
        client.close()


SourceClientDep = Annotated[SourceClient, Depends(get_source_client)]


class SourceOut(BaseModel):
    key: str
    name: str
    publisher: str
    jurisdiction: str
    homepage: str
    terms_url: str
    licence: str
    reuse: str
    commercial_use: str
    attribution: str | None
    rate_limit: str
    terms_checked_on: date
    notes: str
    fetchable: bool
    licence_held: bool
    blocked_reason: str | None
    records: int
    last_fetched: datetime | None


class RecordOut(BaseModel):
    id: uuid.UUID
    drug_slug: str
    drug_name: str
    source_key: str
    source_name: str
    kind: str
    title: str
    url: str | None
    jurisdiction: str
    data: dict
    status: str
    fetched_at: datetime
    changed_at: datetime
    review_note: str | None
    public_summary: dict | None
    reviewer_only: bool


class CodeOut(BaseModel):
    id: uuid.UUID
    drug_slug: str
    drug_name: str
    system: str
    code: str
    display: str | None
    source_key: str
    status: str
    fetched_at: datetime


class RecordDecision(BaseModel):
    action: Literal["accept", "dismiss"]
    # What was checked, e.g. "Matches the CDSCO approval letter dated 2025-03-04". Required to accept.
    note: str | None = Field(None, max_length=1000)
    public_summary: dict[Literal["en", "hi"], str] | None = None

    @model_validator(mode="after")
    def _need_note(self):
        if self.action == "accept" and len((self.note or "").strip()) < 10:
            raise ValueError("Say what you checked (at least 10 characters) before accepting")
        return self


class CodeDecision(BaseModel):
    action: Literal["verify", "reject"]


class FetchRequest(BaseModel):
    sources: list[str] | None = None


def _record_out(r: DrugSourceRecord) -> RecordOut:
    return RecordOut(id=r.id, drug_slug=r.drug.slug, drug_name=r.drug.generic_name, source_key=r.source_key,
                     source_name=SOURCES[r.source_key].name, kind=r.kind, title=r.title, url=r.url,
                     jurisdiction=r.jurisdiction, data=r.data, status=r.status, fetched_at=as_utc(r.fetched_at),
                     changed_at=as_utc(r.changed_at), review_note=r.review_note, public_summary=r.public_summary,
                     reviewer_only=r.kind in REVIEWER_ONLY_KINDS)


@router.get("", response_model=list[SourceOut])
def list_sources(db: DB, _: ReviewerUser) -> list[SourceOut]:
    counts = dict(db.execute(select(DrugSourceRecord.source_key, func.count()).group_by(DrugSourceRecord.source_key)).all())
    last = dict(db.execute(select(SourceSyncRun.source_key, func.max(SourceSyncRun.finished_at))
                           .group_by(SourceSyncRun.source_key)).all())
    out = []
    for s in SOURCES.values():
        out.append(SourceOut(**{k: getattr(s, k) for k in SourceOut.model_fields if hasattr(s, k)},
                             fetchable=s.key in FETCHABLE, licence_held=licence_held(s.key),
                             blocked_reason=NOT_FETCHED.get(s.key), records=counts.get(s.key, 0),
                             last_fetched=as_utc(last.get(s.key))))
    return out


@router.get("/records", response_model=list[RecordOut])
def list_records(
    db: DB, _: ReviewerUser,
    drug: Annotated[str | None, Query(max_length=120)] = None,
    source: Annotated[str | None, Query(max_length=40)] = None,
    status_: Annotated[Literal["new", "accepted", "dismissed"] | None, Query(alias="status")] = "new",
    limit: Annotated[int, Query(ge=1, le=200)] = 100,
) -> list[RecordOut]:
    stmt = select(DrugSourceRecord).join(Drug).order_by(Drug.slug, DrugSourceRecord.source_key, DrugSourceRecord.kind)
    if drug:
        stmt = stmt.where(Drug.slug == drug)
    if source:
        stmt = stmt.where(DrugSourceRecord.source_key == source)
    if status_:
        stmt = stmt.where(DrugSourceRecord.status == status_)
    return [_record_out(r) for r in db.scalars(stmt.limit(limit)).unique()]


@router.post("/records/{record_id}", response_model=RecordOut)
def decide_record(record_id: uuid.UUID, body: RecordDecision, db: DB, user: ReviewerUser) -> RecordOut:
    r = db.get(DrugSourceRecord, record_id)
    if r is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Record not found")
    r.status = "accepted" if body.action == "accept" else "dismissed"
    r.reviewed_by_id, r.reviewed_at, r.review_note = user.id, utcnow(), body.note
    if body.public_summary is not None:
        r.public_summary = {k: v.strip() for k, v in body.public_summary.items() if v.strip()} or None
    record_audit(db, actor_id=user.id, action=f"knowledge.source_record.{r.status}", resource_type="drug_source_record",
                 resource_id=r.id, details={"slug": r.drug.slug, "source": r.source_key, "kind": r.kind, "note": body.note})
    db.commit()
    return _record_out(r)


@router.get("/codes", response_model=list[CodeOut])
def list_codes(
    db: DB, _: ReviewerUser,
    drug: Annotated[str | None, Query(max_length=120)] = None,
    status_: Annotated[Literal["suggested", "verified", "rejected"] | None, Query(alias="status")] = "suggested",
) -> list[CodeOut]:
    stmt = select(DrugCode).join(Drug).order_by(Drug.slug, DrugCode.system, DrugCode.code)
    if drug:
        stmt = stmt.where(Drug.slug == drug)
    if status_:
        stmt = stmt.where(DrugCode.status == status_)
    return [CodeOut(id=c.id, drug_slug=c.drug.slug, drug_name=c.drug.generic_name, system=c.system, code=c.code,
                    display=c.display, source_key=c.source_key, status=c.status, fetched_at=as_utc(c.fetched_at))
            for c in db.scalars(stmt.limit(500)).unique()]


@router.post("/codes/{code_id}")
def decide_code(code_id: uuid.UUID, body: CodeDecision, db: DB, user: ReviewerUser) -> dict:
    c = db.get(DrugCode, code_id)
    if c is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Code not found")
    c.status = "verified" if body.action == "verify" else "rejected"
    c.verified_by_id, c.verified_at = (user.id, utcnow()) if c.status == "verified" else (None, None)
    record_audit(db, actor_id=user.id, action=f"knowledge.drug_code.{c.status}", resource_type="drug_code",
                 resource_id=c.id, details={"slug": c.drug.slug, "system": c.system, "code": c.code})
    db.commit()
    return {"id": str(c.id), "status": c.status}


@router.post("/fetch/{slug}")
def fetch_now(slug: str, body: FetchRequest, db: DB, user: ReviewerUser, client: SourceClientDep) -> dict:
    """Fetch the free sources again for one medicine. Takes a few seconds; results arrive as `new`."""
    d = db.scalar(select(Drug).where(Drug.slug == slug))
    if d is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Medicine not found")
    try:
        sources = parse_sources(",".join(body.sources) if body.sources else None)
    except ValueError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(e)) from e
    outcomes = enrich_drug(db, d, sources, client, actor_id=user.id)
    return {"slug": slug, "results": [o.__dict__ for o in outcomes]}
