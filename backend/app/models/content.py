"""Reviewed medical articles and their sources."""
import enum
import uuid
from datetime import date, datetime

from sqlalchemy import JSON, Date, DateTime, ForeignKey, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, Timestamps, UUIDPk
from app.models.identity import User


class ReviewStatus(str, enum.Enum):
    draft = "draft"
    in_review = "in_review"
    published = "published"
    archived = "archived"


# Sections every article must have before it can be published (PRD module F).
REQUIRED_SECTIONS = (
    "symptoms",
    "causes",
    "risk_factors",
    "diagnosis",
    "treatment",
    "prevention",
    "warning_signs",
)


class MedicalArticle(UUIDPk, Timestamps, Base):
    __tablename__ = "medical_articles"
    __table_args__ = (UniqueConstraint("slug", "language", name="uq_article_slug_language"),)

    slug: Mapped[str] = mapped_column(String(200), index=True)
    language: Mapped[str] = mapped_column(String(10))
    category: Mapped[str] = mapped_column(String(60), index=True)
    title: Mapped[str] = mapped_column(String(300))
    summary: Mapped[str] = mapped_column(Text)
    # {"symptoms": ["..."], "causes": ["..."], ...} -- lists of plain-text paragraphs/bullets.
    content: Mapped[dict] = mapped_column(JSON)
    review_status: Mapped[str] = mapped_column(String(30), default=ReviewStatus.draft.value, index=True)
    author_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"))
    reviewer_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    reviewer: Mapped[User | None] = relationship(foreign_keys=[reviewer_id], lazy="joined")
    sources: Mapped[list["ArticleSource"]] = relationship(cascade="all, delete-orphan", lazy="selectin")


class ArticleSource(UUIDPk, Base):
    __tablename__ = "article_sources"

    article_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("medical_articles.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(300))
    publisher: Mapped[str | None] = mapped_column(String(200))
    url: Mapped[str] = mapped_column(Text)
    published_on: Mapped[date | None] = mapped_column(Date)
