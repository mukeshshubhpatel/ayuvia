"""The standard record formats for the knowledge base.

Seed data and bulk imports (JSON files) both go through these models, so every record is checked
the same way before it reaches the database. docs/medical-knowledge-base.md describes the formats.
"""
import re
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator, model_validator

SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
CODE = re.compile(r"^[a-z0-9_]+$")
BODY_AREAS = ("general", "head", "eyes", "ear_nose_throat", "chest", "heart", "abdomen", "urinary",
              "skin", "muscles_joints", "back", "mind", "nervous_system", "reproductive", "injury")
UrgencyT = Literal["emergency", "urgent", "soon", "routine", "self_care"]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Reference(Strict):
    title: str = Field(min_length=3, max_length=300)
    publisher: str = Field(min_length=2, max_length=200)
    url: HttpUrl
    accessed_on: date | None = None


class SymptomRecord(Strict):
    code: str = Field(max_length=80)
    name_en: str
    name_hi: str | None = None
    body_area: str
    question_en: str
    question_hi: str | None = None
    synonyms: dict[Literal["en", "hi", "hinglish"], list[str]] = Field(default_factory=dict)
    snomed_ct_id: str | None = None
    common: bool = True

    @field_validator("code")
    @classmethod
    def _code(cls, v: str) -> str:
        if not CODE.match(v):
            raise ValueError("symptom code must be lower_snake_case")
        return v

    @field_validator("body_area")
    @classmethod
    def _area(cls, v: str) -> str:
        if v not in BODY_AREAS:
            raise ValueError(f"body_area must be one of {BODY_AREAS}")
        return v


class ConditionContent(Strict):
    """One language of a condition. Lists are short plain-language points."""
    name: str = Field(min_length=2, max_length=200)
    alternative_names: list[str] = Field(default_factory=list)
    description: str | None = None
    symptoms: list[str] = Field(default_factory=list)
    causes: list[str] = Field(default_factory=list)
    risk_factors: list[str] = Field(default_factory=list)
    diagnosis: list[str] = Field(default_factory=list)
    treatment: list[str] = Field(default_factory=list)
    prevention: list[str] = Field(default_factory=list)
    emergency_signs: list[str] = Field(default_factory=list)
    when_to_see_doctor: list[str] = Field(default_factory=list)
    india_notes: list[str] = Field(default_factory=list)


class SymptomLink(Strict):
    code: str
    weight: float = Field(gt=0, le=1, description="How often the symptom occurs in this condition")
    key: bool = False
    warning: bool = False


class ConditionRecord(Strict):
    """Matches the requested disease format: ID, names, description, symptoms, causes, risk factors,
    diagnosis, treatment, prevention, emergency care, references, reviewer and review date."""
    slug: str
    icd10: str | None = None
    icd11: str | None = None
    snomed_ct_id: str | None = None
    body_system: str
    specialty: str | None = None
    urgency: UrgencyT = "routine"
    prevalence: Literal["very_common", "common", "uncommon", "rare"] = "common"
    contagious: bool = False
    min_age: int | None = Field(None, ge=0, le=120)
    max_age: int | None = Field(None, ge=0, le=120)
    sex: Literal["female", "male"] | None = None
    seasonal_months: list[int] | None = None
    india_priority: bool = False
    content: dict[Literal["en", "hi"], ConditionContent]
    symptoms: list[SymptomLink] = Field(default_factory=list)
    references: list[Reference] = Field(default_factory=list)
    reviewed_on: date | None = None

    @field_validator("slug")
    @classmethod
    def _slug(cls, v: str) -> str:
        if not SLUG.match(v):
            raise ValueError("slug must be lowercase words joined by hyphens")
        return v

    @model_validator(mode="after")
    def _checks(self):
        if "en" not in self.content:
            raise ValueError("English content is required")
        if self.seasonal_months and any(m < 1 or m > 12 for m in self.seasonal_months):
            raise ValueError("seasonal_months must be 1-12")
        codes = [s.code for s in self.symptoms]
        if len(codes) != len(set(codes)):
            raise ValueError("a symptom is linked twice")
        return self


class DrugContent(Strict):
    summary: str | None = None
    uses: list[str] = Field(default_factory=list)
    how_to_take: list[str] = Field(default_factory=list)
    common_side_effects: list[str] = Field(default_factory=list)
    serious_side_effects: list[str] = Field(default_factory=list)
    contraindications: list[str] = Field(default_factory=list)
    precautions: list[str] = Field(default_factory=list)
    pregnancy_breastfeeding: list[str] = Field(default_factory=list)
    alcohol: list[str] = Field(default_factory=list)
    missed_dose: list[str] = Field(default_factory=list)


class DrugRecord(Strict):
    slug: str
    generic_name: str
    name_hi: str | None = None
    drug_class: str
    atc_code: str | None = None
    rx_required: bool = True
    nlem_listed: bool | None = None
    forms: list[str] = Field(default_factory=list)
    content: dict[Literal["en", "hi"], DrugContent]
    references: list[Reference] = Field(default_factory=list)
    reviewed_on: date | None = None

    @field_validator("slug")
    @classmethod
    def _slug(cls, v: str) -> str:
        if not SLUG.match(v):
            raise ValueError("slug must be lowercase words joined by hyphens")
        return v

    @model_validator(mode="after")
    def _en(self):
        if "en" not in self.content:
            raise ValueError("English content is required")
        return self


class BrandRecord(Strict):
    brand_name: str
    manufacturer: str | None = None
    dosage_form: str
    strength: str
    ingredients: list[tuple[str, str | None]] = Field(min_length=1, description="(drug slug, strength)")
    source: str | None = None


class InteractionText(Strict):
    effect: str
    mechanism: str | None = None
    management: str


class InteractionRecord(Strict):
    drugs: tuple[str, str]
    severity: Literal["contraindicated", "major", "moderate", "minor"]
    text: dict[Literal["en", "hi"], InteractionText]
    references: list[Reference] = Field(min_length=1)

    @model_validator(mode="after")
    def _pair(self):
        if self.drugs[0] == self.drugs[1]:
            raise ValueError("an interaction needs two different medicines")
        if "en" not in self.text:
            raise ValueError("English text is required")
        return self
