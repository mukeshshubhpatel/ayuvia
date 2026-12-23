"""Public, reviewed health articles (PRD module F)."""
import uuid
from datetime import date, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import or_, select

from app.core.database import as_utc
from app.core.deps import DB
from app.core.pagination import Page, PageParams, page_params, paginate
from app.models.content import MedicalArticle, ReviewStatus

router = APIRouter(prefix="/articles", tags=["articles"])

CATEGORIES = {
    "diabetes": ("Diabetes", "मधुमेह"),
    "heart": ("Heart disease", "हृदय रोग"),
    "cancer": ("Cancer", "कैंसर"),
    "hypertension": ("Hypertension", "उच्च रक्तचाप"),
    "respiratory": ("Respiratory conditions", "श्वसन रोग"),
    "mental-health": ("Mental health", "मानसिक स्वास्थ्य"),
    "womens-health": ("Women's health", "महिला स्वास्थ्य"),
    "child-health": ("Child health", "बाल स्वास्थ्य"),
    "nutrition": ("Nutrition", "पोषण"),
    "infectious": ("Infectious diseases", "संक्रामक रोग"),
}


class SourceOut(BaseModel):
    title: str
    publisher: str | None
    url: str
    published_on: date | None


class ArticleCard(BaseModel):
    id: uuid.UUID
    slug: str
    language: str
    category: str
    title: str
    summary: str
    reviewed_at: datetime | None


class ArticleDetail(ArticleCard):
    content: dict[str, list[str]]
    sources: list[SourceOut]
    reviewer_name: str | None
    available_languages: list[str]


class CategoryOut(BaseModel):
    slug: str
    name: str
    name_hi: str


def _card(a: MedicalArticle) -> ArticleCard:
    return ArticleCard(id=a.id, slug=a.slug, language=a.language, category=a.category, title=a.title,
                       summary=a.summary, reviewed_at=as_utc(a.reviewed_at))


@router.get("/categories", response_model=list[CategoryOut])
def categories() -> list[CategoryOut]:
    return [CategoryOut(slug=k, name=v[0], name_hi=v[1]) for k, v in CATEGORIES.items()]


@router.get("", response_model=Page[ArticleCard])
def list_articles(
    db: DB,
    params: Annotated[PageParams, Depends(page_params)],
    lang: Literal["en", "hi"] = "en",
    category: str | None = None,
    q: Annotated[str | None, Query(max_length=100)] = None,
) -> Page[ArticleCard]:
    stmt = select(MedicalArticle).where(
        MedicalArticle.review_status == ReviewStatus.published.value, MedicalArticle.language == lang)
    if category:
        stmt = stmt.where(MedicalArticle.category == category)
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(or_(MedicalArticle.title.ilike(like), MedicalArticle.summary.ilike(like)))
    rows, total = paginate(db, stmt.order_by(MedicalArticle.published_at.desc()), params)
    return Page(items=[_card(a) for a in rows], total=total, page=params.page, page_size=params.page_size)


@router.get("/{slug}", response_model=ArticleDetail)
def get_article(slug: str, db: DB, lang: Literal["en", "hi"] = "en") -> ArticleDetail:
    versions = {a.language: a for a in db.scalars(select(MedicalArticle).where(
        MedicalArticle.slug == slug, MedicalArticle.review_status == ReviewStatus.published.value))}
    a = versions.get(lang) or versions.get("en") or next(iter(versions.values()), None)
    if a is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Article not found")
    return ArticleDetail(
        **_card(a).model_dump(), content=a.content,
        sources=[SourceOut(title=s.title, publisher=s.publisher, url=s.url, published_on=s.published_on)
                 for s in a.sources],
        reviewer_name=a.reviewer.full_name if a.reviewer else None,
        available_languages=sorted(versions),
    )
