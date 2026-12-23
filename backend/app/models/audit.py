"""Tamper-evident audit log: every row carries a hash of itself chained to the previous row."""
import hashlib
import json
import uuid
from datetime import UTC, datetime

from sqlalchemy import JSON, DateTime, Integer, String, Uuid, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.core.database import Base, as_utc, utcnow


class AuditLog(Base):
    __tablename__ = "audit_logs"

    seq: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    actor_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, index=True)
    action: Mapped[str] = mapped_column(String(80))
    resource_type: Mapped[str] = mapped_column(String(60))
    resource_id: Mapped[str | None] = mapped_column(String(64))
    # Identifiers and status values only. Never names, phone numbers, reasons or medical details.
    details: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    prev_hash: Mapped[str] = mapped_column(String(64))
    row_hash: Mapped[str] = mapped_column(String(64))


def _digest(prev_hash: str, actor_id, action, resource_type, resource_id, details, created_at: datetime) -> str:
    body = json.dumps(
        [prev_hash, str(actor_id) if actor_id else None, action, resource_type, resource_id, details,
         as_utc(created_at).astimezone(UTC).replace(tzinfo=None).isoformat(timespec="microseconds")],
        sort_keys=True, separators=(",", ":"), default=str,
    )
    return hashlib.sha256(body.encode()).hexdigest()


def record_audit(
    db: Session,
    *,
    actor_id: uuid.UUID | None,
    action: str,
    resource_type: str,
    resource_id: uuid.UUID | str | None = None,
    details: dict | None = None,
) -> None:
    """Add an audit row to the current transaction (committed with the change it describes).

    The chain is written in one process here; with several API workers on PostgreSQL,
    take an advisory lock around this insert so two rows cannot claim the same prev_hash.
    """
    prev = db.execute(select(AuditLog.row_hash).order_by(AuditLog.seq.desc()).limit(1)).scalar()
    prev_hash = prev or "0" * 64
    created_at = utcnow()
    rid = str(resource_id) if resource_id else None
    db.add(AuditLog(
        actor_id=actor_id, action=action, resource_type=resource_type, resource_id=rid, details=details,
        created_at=created_at, prev_hash=prev_hash,
        row_hash=_digest(prev_hash, actor_id, action, resource_type, rid, details, created_at),
    ))
    db.flush()


def verify_audit_chain(db: Session) -> tuple[bool, int | None]:
    """Return (intact, first_bad_seq)."""
    prev_hash = "0" * 64
    for row in db.execute(select(AuditLog).order_by(AuditLog.seq)).scalars():
        expected = _digest(prev_hash, row.actor_id, row.action, row.resource_type, row.resource_id,
                           row.details, row.created_at)
        if row.prev_hash != prev_hash or row.row_hash != expected:
            return False, row.seq
        prev_hash = row.row_hash
    return True, None
