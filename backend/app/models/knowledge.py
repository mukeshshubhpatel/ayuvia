"""Structured medical knowledge base: symptoms, conditions, medicines, brands and interactions.

Every clinical record carries references, a reviewer and review dates. Nothing is shown to the
public until it is `published`, and imports always arrive as `draft` (see app/knowledge/loader.py).
"""
import enum
import uuid
from datetime import date, datetime

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, Timestamps, UUIDPk
from app.models.identity import User


class Urgency(str, enum.Enum):
    """How soon someone with this condition (or result) should get care. Ordered, most urgent first."""
    emergency = "emergency"   # call 108/112 or go to an emergency department now
    urgent = "urgent"         # see a doctor within 24 hours
    soon = "soon"             # see a doctor within 2-3 days
    routine = "routine"       # book a routine appointment
    self_care = "self_care"   # usually manageable at home, with clear return advice


URGENCY_ORDER = [u.value for u in Urgency]


class Prevalence(str, enum.Enum):
    very_common = "very_common"
    common = "common"
    uncommon = "uncommon"
    rare = "rare"


class Reviewed:
    """Clinical review fields shared by conditions and medicines."""
    review_status: Mapped[str] = mapped_column(String(30), default="draft", index=True)
    reviewer_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    next_review_due: Mapped[date | None] = mapped_column(Date)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    source: Mapped[str | None] = mapped_column(String(200))  # where the record came from (seed, import file)


# ---------------------------------------------------------------- symptoms

class Symptom(UUIDPk, Base):
    __tablename__ = "symptoms"

    code: Mapped[str] = mapped_column(String(80), unique=True)
    name_en: Mapped[str] = mapped_column(String(150))
    name_hi: Mapped[str | None] = mapped_column(String(150))
    # {"en": [...], "hi": [...], "hinglish": [...]}: words people actually use, matched in free text.
    synonyms: Mapped[dict] = mapped_column(JSON, default=dict)
    body_area: Mapped[str] = mapped_column(String(40), index=True)
    question_en: Mapped[str] = mapped_column(String(250))
    question_hi: Mapped[str | None] = mapped_column(String(250))
    snomed_ct_id: Mapped[str | None] = mapped_column(String(30))
    # Shown in the picker; rare/technical ones are only reached by follow-up questions.
    common: Mapped[bool] = mapped_column(Boolean, default=True)


# ---------------------------------------------------------------- conditions

class Condition(UUIDPk, Timestamps, Reviewed, Base):
    __tablename__ = "conditions"

    slug: Mapped[str] = mapped_column(String(120), unique=True)
    icd10_code: Mapped[str | None] = mapped_column(String(20), index=True)
    icd11_code: Mapped[str | None] = mapped_column(String(20))
    snomed_ct_id: Mapped[str | None] = mapped_column(String(30))
    body_system: Mapped[str] = mapped_column(String(60), index=True)
    specialty_slug: Mapped[str | None] = mapped_column(String(80))  # who to see; links to doctor search
    urgency: Mapped[str] = mapped_column(String(20), default=Urgency.routine.value)
    prevalence: Mapped[str] = mapped_column(String(20), default=Prevalence.common.value)
    contagious: Mapped[bool] = mapped_column(Boolean, default=False)
    min_age: Mapped[int | None] = mapped_column(Integer)
    max_age: Mapped[int | None] = mapped_column(Integer)
    sex: Mapped[str | None] = mapped_column(String(10))  # "female" / "male" when only one sex can have it
    seasonal_months: Mapped[list | None] = mapped_column(JSON)  # e.g. monsoon [7, 8, 9, 10]
    india_priority: Mapped[bool] = mapped_column(Boolean, default=False)
    # Lower-case names, alternative names (all languages) and codes, for search. Set by the loader.
    search_text: Mapped[str] = mapped_column(Text, default="")

    texts: Mapped[list["ConditionText"]] = relationship(cascade="all, delete-orphan", lazy="selectin")
    symptom_links: Mapped[list["ConditionSymptom"]] = relationship(cascade="all, delete-orphan", lazy="selectin")
    references: Mapped[list["ConditionReference"]] = relationship(cascade="all, delete-orphan", lazy="selectin")
    reviewer: Mapped[User | None] = relationship(foreign_keys="Condition.reviewer_id", lazy="joined")


# Fields a condition needs (in English) before it can be published.
CONDITION_REQUIRED_FIELDS = (
    "name", "description", "symptoms", "causes", "risk_factors", "diagnosis",
    "treatment", "prevention", "emergency_signs",
)
CONDITION_TEXT_FIELDS = CONDITION_REQUIRED_FIELDS + ("alternative_names", "when_to_see_doctor", "india_notes")


class ConditionText(UUIDPk, Base):
    """Content in one language. Missing fields fall back to English when shown."""
    __tablename__ = "condition_texts"
    __table_args__ = (UniqueConstraint("condition_id", "language", name="uq_condition_text_language"),)

    condition_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("conditions.id", ondelete="CASCADE"), index=True)
    language: Mapped[str] = mapped_column(String(10))
    name: Mapped[str] = mapped_column(String(200))
    # {"alternative_names": [...], "description": "...", "symptoms": [...], ...}
    fields: Mapped[dict] = mapped_column(JSON, default=dict)


class ConditionSymptom(Base):
    """How often a symptom occurs in a condition (0-1), used by the symptom checker."""
    __tablename__ = "condition_symptoms"
    __table_args__ = (CheckConstraint("weight > 0 AND weight <= 1", name="ck_condition_symptom_weight"),)

    condition_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("conditions.id", ondelete="CASCADE"), primary_key=True)
    symptom_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("symptoms.id", ondelete="CASCADE"), primary_key=True)
    weight: Mapped[float] = mapped_column(Float)
    is_key: Mapped[bool] = mapped_column(Boolean, default=False)       # cardinal feature
    is_warning: Mapped[bool] = mapped_column(Boolean, default=False)   # danger sign: always ask about it

    symptom: Mapped[Symptom] = relationship(lazy="joined")


class ConditionReference(UUIDPk, Base):
    __tablename__ = "condition_references"

    condition_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("conditions.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(300))
    publisher: Mapped[str] = mapped_column(String(200))
    url: Mapped[str] = mapped_column(Text)
    accessed_on: Mapped[date | None] = mapped_column(Date)


# ---------------------------------------------------------------- medicines

class Drug(UUIDPk, Timestamps, Reviewed, Base):
    """A generic medicine (active ingredient), named by its INN."""
    __tablename__ = "drugs"

    slug: Mapped[str] = mapped_column(String(120), unique=True)
    generic_name: Mapped[str] = mapped_column(String(200), unique=True)
    name_hi: Mapped[str | None] = mapped_column(String(200))
    drug_class: Mapped[str] = mapped_column(String(150))
    atc_code: Mapped[str | None] = mapped_column(String(20))
    rx_required: Mapped[bool] = mapped_column(Boolean, default=True)
    nlem_listed: Mapped[bool | None] = mapped_column(Boolean)  # National List of Essential Medicines
    forms: Mapped[list] = mapped_column(JSON, default=list)
    search_text: Mapped[str] = mapped_column(Text, default="")  # generic, Hindi, class and brand names

    texts: Mapped[list["DrugText"]] = relationship(cascade="all, delete-orphan", lazy="selectin")
    references: Mapped[list["DrugReference"]] = relationship(cascade="all, delete-orphan", lazy="selectin")
    reviewer: Mapped[User | None] = relationship(foreign_keys="Drug.reviewer_id", lazy="joined")


DRUG_REQUIRED_FIELDS = ("summary", "uses", "common_side_effects", "serious_side_effects",
                        "contraindications", "precautions")
DRUG_TEXT_FIELDS = DRUG_REQUIRED_FIELDS + ("how_to_take", "pregnancy_breastfeeding", "alcohol", "missed_dose")


class DrugText(UUIDPk, Base):
    __tablename__ = "drug_texts"
    __table_args__ = (UniqueConstraint("drug_id", "language", name="uq_drug_text_language"),)

    drug_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("drugs.id", ondelete="CASCADE"), index=True)
    language: Mapped[str] = mapped_column(String(10))
    fields: Mapped[dict] = mapped_column(JSON, default=dict)


class DrugReference(UUIDPk, Base):
    __tablename__ = "drug_references"

    drug_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("drugs.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(300))
    publisher: Mapped[str] = mapped_column(String(200))
    url: Mapped[str] = mapped_column(Text)


class BrandStatus(str, enum.Enum):
    unverified = "unverified"  # entered, not yet checked against the label / CDSCO approval
    verified = "verified"
    withdrawn = "withdrawn"    # banned or discontinued: shown with a warning, never as current


class DrugBrand(UUIDPk, Timestamps, Base):
    """A product sold in India under a brand name. Combination products have several ingredients."""
    __tablename__ = "drug_brands"
    __table_args__ = (UniqueConstraint("brand_name", "strength", "dosage_form", name="uq_brand_product"),)

    brand_name: Mapped[str] = mapped_column(String(200), index=True)
    manufacturer: Mapped[str | None] = mapped_column(String(200))
    dosage_form: Mapped[str] = mapped_column(String(60))
    strength: Mapped[str] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(20), default=BrandStatus.unverified.value, index=True)
    source: Mapped[str | None] = mapped_column(String(300))
    verified_by_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"))
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    ingredients: Mapped[list["BrandIngredient"]] = relationship(cascade="all, delete-orphan", lazy="selectin")


class BrandIngredient(Base):
    __tablename__ = "brand_ingredients"

    brand_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("drug_brands.id", ondelete="CASCADE"), primary_key=True)
    drug_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("drugs.id", ondelete="CASCADE"), primary_key=True, index=True)
    strength: Mapped[str | None] = mapped_column(String(60))

    drug: Mapped[Drug] = relationship(lazy="joined")


class InteractionSeverity(str, enum.Enum):
    contraindicated = "contraindicated"
    major = "major"
    moderate = "moderate"
    minor = "minor"


SEVERITY_ORDER = [s.value for s in InteractionSeverity]


class DrugInteraction(UUIDPk, Timestamps, Reviewed, Base):
    """One interaction between two generics. Stored once, with drug_a_id < drug_b_id."""
    __tablename__ = "drug_interactions"
    __table_args__ = (
        UniqueConstraint("drug_a_id", "drug_b_id", name="uq_interaction_pair"),
        CheckConstraint("drug_a_id <> drug_b_id", name="ck_interaction_distinct"),
    )

    drug_a_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("drugs.id", ondelete="CASCADE"), index=True)
    drug_b_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("drugs.id", ondelete="CASCADE"), index=True)
    severity: Mapped[str] = mapped_column(String(20))
    # {"en": {"effect": "...", "mechanism": "...", "management": "..."}, "hi": {...}}
    texts: Mapped[dict] = mapped_column(JSON)
    references: Mapped[list] = mapped_column(JSON, default=list)  # [{"title","publisher","url"}]

    drug_a: Mapped[Drug] = relationship(foreign_keys=[drug_a_id], lazy="joined")
    drug_b: Mapped[Drug] = relationship(foreign_keys=[drug_b_id], lazy="joined")
