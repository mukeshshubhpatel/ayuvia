"""Platform administration: verification queues, content review, account control, audit log."""
import uuid
from datetime import datetime, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select

from app.core.database import as_utc, utcnow
from app.core.deps import DB, AdminUser, ReviewerUser
from app.core.pagination import Page, PageParams, page_params, paginate
from app.models.audit import AuditLog, record_audit, verify_audit_chain
from app.models.content import REQUIRED_SECTIONS, MedicalArticle, ReviewStatus
from app.models.directory import Doctor, Hospital, VerificationStatus
from app.models.identity import Role, User, UserRole, UserStatus
from app.models.scheduling import Appointment
from app.modules.doctors.router import to_detail
from app.modules.doctors.schemas import DoctorDetail
from app.modules.hospitals.router import HospitalCard, hospital_card

router = APIRouter(prefix="/admin", tags=["admin"])


class Dashboard(BaseModel):
    users_total: int
    patients_total: int
    doctors_by_status: dict[str, int]
    hospitals_by_status: dict[str, int]
    appointments_by_status: dict[str, int]
    appointments_last_7_days: int
    articles_by_status: dict[str, int]
    deletion_requests: int
    audit_chain_intact: bool


class VerificationDecision(BaseModel):
    decision: Literal["verified", "rejected", "suspended", "pending"]
    # What was checked, e.g. "NMC Indian Medical Register search, 2026-12-21". Required to verify.
    evidence: str | None = Field(None, max_length=1000)
    notes: str | None = Field(None, max_length=1000)


class ReviewDecision(BaseModel):
    decision: Literal["publish", "return_to_draft", "archive"]


class AdminArticle(BaseModel):
    id: uuid.UUID
    slug: str
    language: str
    title: str
    category: str
    review_status: str
    missing_sections: list[str]
    updated_at: datetime


class UserAdminOut(BaseModel):
    id: uuid.UUID
    full_name: str
    phone_masked: str
    roles: list[str]
    status: str
    created_at: datetime


class StatusUpdate(BaseModel):
    status: Literal["active", "suspended"]
    reason: str = Field(min_length=3, max_length=500)


class AuditOut(BaseModel):
    seq: int
    actor_id: uuid.UUID | None
    action: str
    resource_type: str
    resource_id: str | None
    details: dict | None
    created_at: datetime


def _counts(db, column) -> dict[str, int]:
    return dict(db.execute(select(column, func.count()).group_by(column)).all())


@router.get("/dashboard", response_model=Dashboard)
def dashboard(_: AdminUser, db: DB) -> Dashboard:
    intact, _bad = verify_audit_chain(db)
    return Dashboard(
        users_total=db.scalar(select(func.count()).select_from(User)) or 0,
        patients_total=db.scalar(select(func.count()).select_from(UserRole).where(UserRole.role == "patient")) or 0,
        doctors_by_status=_counts(db, Doctor.verification_status),
        hospitals_by_status=_counts(db, Hospital.verification_status),
        appointments_by_status=_counts(db, Appointment.status),
        appointments_last_7_days=db.scalar(select(func.count()).select_from(Appointment)
                                           .where(Appointment.created_at >= utcnow() - timedelta(days=7))) or 0,
        articles_by_status=_counts(db, MedicalArticle.review_status),
        deletion_requests=db.scalar(select(func.count()).select_from(User)
                                    .where(User.status == UserStatus.deletion_requested.value)) or 0,
        audit_chain_intact=intact,
    )


# ---- Doctor verification ----

@router.get("/doctors", response_model=Page[DoctorDetail])
def doctor_queue(
    _: AdminUser, db: DB, params: Annotated[PageParams, Depends(page_params)],
    status_filter: Annotated[str, Query(alias="status")] = "pending",
) -> Page[DoctorDetail]:
    stmt = select(Doctor).where(Doctor.verification_status == status_filter).order_by(Doctor.created_at)
    rows, total = paginate(db, stmt, params)
    return Page(items=[to_detail(d) for d in rows], total=total, page=params.page, page_size=params.page_size)


@router.post("/doctors/{doctor_id}/verification", response_model=DoctorDetail)
def decide_doctor(doctor_id: uuid.UUID, body: VerificationDecision, admin: AdminUser, db: DB) -> DoctorDetail:
    doc = db.get(Doctor, doctor_id)
    if doc is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Doctor not found")
    if body.decision == "verified" and not (body.evidence and body.evidence.strip()):
        raise HTTPException(status.HTTP_400_BAD_REQUEST,
                            "Record what you checked (e.g. council register lookup) before verifying")
    if doc.user_id == admin.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You cannot verify your own profile")
    previous = doc.verification_status
    doc.verification_status = body.decision
    doc.verification_notes = body.notes
    if body.decision == "verified":
        doc.verified_at, doc.verified_by, doc.verification_evidence = utcnow(), admin.id, body.evidence
    record_audit(db, actor_id=admin.id, action=f"doctor.{body.decision}", resource_type="doctor",
                 resource_id=doc.id, details={"from": previous})
    db.commit()
    return to_detail(doc)


# ---- Hospital verification ----

@router.get("/hospitals", response_model=Page[HospitalCard])
def hospital_queue(
    _: AdminUser, db: DB, params: Annotated[PageParams, Depends(page_params)],
    status_filter: Annotated[str, Query(alias="status")] = "pending",
) -> Page[HospitalCard]:
    stmt = select(Hospital).where(Hospital.verification_status == status_filter).order_by(Hospital.created_at)
    rows, total = paginate(db, stmt, params)
    return Page(items=[hospital_card(h) for h in rows], total=total, page=params.page, page_size=params.page_size)


@router.post("/hospitals/{hospital_id}/verification", response_model=HospitalCard)
def decide_hospital(hospital_id: uuid.UUID, body: VerificationDecision, admin: AdminUser, db: DB) -> HospitalCard:
    h = db.get(Hospital, hospital_id)
    if h is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Hospital not found")
    if body.decision == "verified" and not (body.evidence and body.evidence.strip()):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Record what you checked before verifying")
    previous = h.verification_status
    h.verification_status = body.decision
    if body.decision == "verified":
        h.verified_at, h.verified_by, h.verification_evidence = utcnow(), admin.id, body.evidence
    record_audit(db, actor_id=admin.id, action=f"hospital.{body.decision}", resource_type="hospital",
                 resource_id=h.id, details={"from": previous})
    db.commit()
    return hospital_card(h)


# ---- Medical content review ----

def _missing(a: MedicalArticle) -> list[str]:
    return [s for s in REQUIRED_SECTIONS if not (a.content or {}).get(s)]


@router.get("/articles", response_model=list[AdminArticle])
def article_queue(
    _: ReviewerUser, db: DB, status_filter: Annotated[str, Query(alias="status")] = "in_review",
) -> list[AdminArticle]:
    rows = db.scalars(select(MedicalArticle).where(MedicalArticle.review_status == status_filter)
                      .order_by(MedicalArticle.updated_at))
    return [AdminArticle(id=a.id, slug=a.slug, language=a.language, title=a.title, category=a.category,
                         review_status=a.review_status, missing_sections=_missing(a),
                         updated_at=as_utc(a.updated_at)) for a in rows]


@router.post("/articles/{article_id}/review", response_model=AdminArticle)
def review_article(article_id: uuid.UUID, body: ReviewDecision, reviewer: ReviewerUser, db: DB) -> AdminArticle:
    a = db.get(MedicalArticle, article_id)
    if a is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Article not found")
    if body.decision == "publish":
        if missing := _missing(a):
            raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Missing required sections: {', '.join(missing)}")
        if not a.sources:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "An article needs at least one source")
        if a.author_id == reviewer.id:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "A second person must review your own article")
        a.review_status = ReviewStatus.published.value
        a.reviewer_id, a.reviewed_at = reviewer.id, utcnow()
        a.published_at = a.published_at or utcnow()
    elif body.decision == "return_to_draft":
        a.review_status = ReviewStatus.draft.value
    else:
        a.review_status = ReviewStatus.archived.value
    record_audit(db, actor_id=reviewer.id, action=f"article.{body.decision}", resource_type="article", resource_id=a.id)
    db.commit()
    return AdminArticle(id=a.id, slug=a.slug, language=a.language, title=a.title, category=a.category,
                        review_status=a.review_status, missing_sections=_missing(a), updated_at=as_utc(a.updated_at))


# ---- Users ----

def _mask(phone: str) -> str:
    return phone[:5] + "*****" + phone[-2:]


@router.get("/users", response_model=Page[UserAdminOut])
def list_users(
    _: AdminUser, db: DB, params: Annotated[PageParams, Depends(page_params)],
    status_filter: Annotated[str | None, Query(alias="status")] = None,
    role: Role | None = None,
) -> Page[UserAdminOut]:
    stmt = select(User).order_by(User.created_at.desc())
    if status_filter:
        stmt = stmt.where(User.status == status_filter)
    if role:
        stmt = stmt.where(User.roles.any(UserRole.role == role.value))
    rows, total = paginate(db, stmt, params)
    return Page(items=[UserAdminOut(id=u.id, full_name=u.full_name, phone_masked=_mask(u.phone), roles=u.role_names,
                                    status=u.status, created_at=as_utc(u.created_at)) for u in rows],
                total=total, page=params.page, page_size=params.page_size)


@router.post("/users/{user_id}/status", response_model=UserAdminOut)
def set_user_status(user_id: uuid.UUID, body: StatusUpdate, admin: AdminUser, db: DB) -> UserAdminOut:
    u = db.get(User, user_id)
    if u is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    if u.id == admin.id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "You cannot change your own status")
    u.status = body.status
    if body.status == "suspended":
        u.token_version += 1  # sign them out everywhere
    record_audit(db, actor_id=admin.id, action=f"user.{body.status}", resource_type="user", resource_id=u.id)
    db.commit()
    return UserAdminOut(id=u.id, full_name=u.full_name, phone_masked=_mask(u.phone), roles=u.role_names,
                        status=u.status, created_at=as_utc(u.created_at))


# ---- Audit ----

@router.get("/audit-logs", response_model=list[AuditOut])
def audit_logs(
    _: AdminUser, db: DB,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    action: str | None = None,
    resource_type: str | None = None,
) -> list[AuditOut]:
    stmt = select(AuditLog).order_by(AuditLog.seq.desc()).limit(limit)
    if action:
        stmt = stmt.where(AuditLog.action == action)
    if resource_type:
        stmt = stmt.where(AuditLog.resource_type == resource_type)
    return [AuditOut(seq=r.seq, actor_id=r.actor_id, action=r.action, resource_type=r.resource_type,
                     resource_id=r.resource_id, details=r.details, created_at=as_utc(r.created_at))
            for r in db.scalars(stmt)]


@router.get("/audit-logs/verify")
def audit_verify(_: AdminUser, db: DB) -> dict:
    intact, bad = verify_audit_chain(db)
    return {"intact": intact, "first_bad_seq": bad}
