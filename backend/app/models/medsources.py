"""Facts about medicines collected from outside sources, kept apart from our own reviewed text.

Every row names its source (a key in app/knowledge/sources/registry.py), when it was fetched and a hash of
what was fetched, so changes can be seen at the next run. Nothing here is shown to patients until a
reviewer accepts it, and even then only where the source's licence allows (see app/knowledge/sources/policy.py).
"""
import uuid
from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, Timestamps, UUIDPk, utcnow
from app.models.knowledge import Drug


class DrugCode(UUIDPk, Timestamps, Base):
    """An identifier for a medicine in another system: RxNorm, UNII, PubChem, SNOMED CT, ABDM."""
    __tablename__ = "drug_codes"
    __table_args__ = (UniqueConstraint("drug_id", "system", "code", name="uq_drug_code"),)

    drug_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("drugs.id", ondelete="CASCADE"), index=True)
    system: Mapped[str] = mapped_column(String(30), index=True)
    code: Mapped[str] = mapped_column(String(80))
    display: Mapped[str | None] = mapped_column(String(300))
    source_key: Mapped[str] = mapped_column(String(40))
    status: Mapped[str] = mapped_column(String(20), default="suggested", index=True)  # suggested | verified | rejected
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    verified_by_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"))
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    drug: Mapped[Drug] = relationship(lazy="joined")


class DrugSourceRecord(UUIDPk, Timestamps, Base):
    """One thing a source says about a medicine: a label, an approval, a recall list, a leaflet link."""
    __tablename__ = "drug_source_records"
    __table_args__ = (UniqueConstraint("drug_id", "source_key", "kind", "external_id", name="uq_drug_source_record"),)

    drug_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("drugs.id", ondelete="CASCADE"), index=True)
    source_key: Mapped[str] = mapped_column(String(40), index=True)
    kind: Mapped[str] = mapped_column(String(40), index=True)
    external_id: Mapped[str] = mapped_column(String(300))
    title: Mapped[str] = mapped_column(String(400))
    url: Mapped[str | None] = mapped_column(Text)
    jurisdiction: Mapped[str] = mapped_column(String(10))  # IN | US | INTL
    data: Mapped[dict] = mapped_column(JSON, default=dict)
    content_hash: Mapped[str] = mapped_column(String(64))
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)  # content last differed
    # new: not yet looked at | accepted: a reviewer checked it | dismissed: not relevant or wrong
    # A record whose content changes goes back to `new`.
    status: Mapped[str] = mapped_column(String(20), default="new", index=True)
    reviewed_by_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    review_note: Mapped[str | None] = mapped_column(Text)
    # Patient-facing wording written by the reviewer (for sources we may not quote), {"en": "...", "hi": "..."}.
    public_summary: Mapped[dict | None] = mapped_column(JSON)

    drug: Mapped[Drug] = relationship(lazy="joined")


class SourceSyncRun(UUIDPk, Base):
    """One fetch from one source for one medicine: the update history."""
    __tablename__ = "source_sync_runs"

    drug_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("drugs.id", ondelete="CASCADE"), index=True)
    source_key: Mapped[str] = mapped_column(String(40), index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    outcome: Mapped[str] = mapped_column(String(20))  # ok | nothing_found | blocked | error
    created: Mapped[int] = mapped_column(Integer, default=0)
    changed: Mapped[int] = mapped_column(Integer, default=0)
    unchanged: Mapped[int] = mapped_column(Integer, default=0)
    message: Mapped[str | None] = mapped_column(Text)
    actor_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"))
