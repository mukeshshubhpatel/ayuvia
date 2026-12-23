"""Write validated knowledge records to the database (insert or update by natural key)."""
import uuid
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime, time, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import utcnow
from app.knowledge.schemas import BrandRecord, ConditionRecord, DrugRecord, InteractionRecord, SymptomRecord
from app.models.knowledge import (
    CONDITION_REQUIRED_FIELDS,
    DRUG_REQUIRED_FIELDS,
    BrandIngredient,
    Condition,
    ConditionReference,
    ConditionSymptom,
    ConditionText,
    Drug,
    DrugBrand,
    DrugInteraction,
    DrugReference,
    DrugText,
    Symptom,
)

REVIEW_INTERVAL = timedelta(days=365)


@dataclass
class LoadReport:
    created: int = 0
    updated: int = 0
    skipped: list[str] = field(default_factory=list)

    def __str__(self) -> str:
        s = f"{self.created} created, {self.updated} updated"
        if self.skipped:
            s += f", {len(self.skipped)} skipped (published; use --replace-published): {', '.join(self.skipped[:10])}"
        return s


@dataclass
class Review:
    """How loaded records are marked. Imports are always drafts; the seed passes its reviewer."""
    status: str = "draft"
    reviewer_id: uuid.UUID | None = None
    source: str | None = None
    replace_published: bool = False


def _stamp(obj, review: Review, reviewed_on) -> None:
    obj.review_status = review.status
    obj.source = review.source
    if review.status == "published":
        when = datetime.combine(reviewed_on, time(12), tzinfo=UTC) if reviewed_on else utcnow()
        obj.reviewer_id, obj.reviewed_at = review.reviewer_id, when
        obj.published_at = obj.published_at or utcnow()
        obj.next_review_due = (when + REVIEW_INTERVAL).date()
    else:
        obj.reviewer_id = obj.reviewed_at = obj.published_at = None


def _clear(db: Session, obj, *collections: str) -> None:
    """Delete an existing record's child rows before new ones are added (avoids unique clashes on flush)."""
    for name in collections:
        getattr(obj, name).clear()
    db.flush()


def _may_replace(existing, review: Review, report: LoadReport, key: str) -> bool:
    if existing is not None and existing.review_status == "published" and review.status != "published":
        if not review.replace_published:
            report.skipped.append(key)
            return False
    return True


def load_symptoms(db: Session, records: Iterable[SymptomRecord]) -> LoadReport:
    report = LoadReport()
    for r in records:
        s = db.scalar(select(Symptom).where(Symptom.code == r.code))
        if s is None:
            s = Symptom(code=r.code)
            db.add(s)
            report.created += 1
        else:
            report.updated += 1
        s.name_en, s.name_hi, s.body_area = r.name_en, r.name_hi, r.body_area
        s.question_en, s.question_hi = r.question_en, r.question_hi
        s.synonyms, s.snomed_ct_id, s.common = dict(r.synonyms), r.snomed_ct_id, r.common
    db.flush()
    return report


def load_conditions(db: Session, records: Iterable[ConditionRecord], review: Review) -> LoadReport:
    report = LoadReport()
    symptoms = {s.code: s for s in db.scalars(select(Symptom))}
    for r in records:
        unknown = [l.code for l in r.symptoms if l.code not in symptoms]
        if unknown:
            raise ValueError(f"{r.slug}: unknown symptom codes {unknown}; load symptoms first")
        c = db.scalar(select(Condition).where(Condition.slug == r.slug))
        if not _may_replace(c, review, report, r.slug):
            continue
        if c is None:
            c = Condition(slug=r.slug)
            db.add(c)
            report.created += 1
        else:
            report.updated += 1
            _clear(db, c, "texts", "symptom_links", "references")
        c.icd10_code, c.icd11_code, c.snomed_ct_id = r.icd10, r.icd11, r.snomed_ct_id
        c.body_system, c.specialty_slug, c.urgency, c.prevalence = r.body_system, r.specialty, r.urgency, r.prevalence
        c.contagious, c.min_age, c.max_age, c.sex = r.contagious, r.min_age, r.max_age, r.sex
        c.seasonal_months, c.india_priority = r.seasonal_months, r.india_priority
        _stamp(c, review, r.reviewed_on)
        c.texts = [ConditionText(language=lang, name=t.name, fields=t.model_dump(exclude={"name"}, exclude_defaults=True))
                   for lang, t in r.content.items()]
        c.symptom_links = [ConditionSymptom(symptom_id=symptoms[l.code].id, weight=l.weight, is_key=l.key,
                                            is_warning=l.warning) for l in r.symptoms]
        names = [t.name for t in r.content.values()] + [a for t in r.content.values() for a in t.alternative_names]
        c.search_text = " | ".join([r.slug.replace("-", " "), *(n.lower() for n in names), (r.icd10 or "").lower()])
        c.references = [ConditionReference(title=ref.title, publisher=ref.publisher, url=str(ref.url),
                                           accessed_on=ref.accessed_on) for ref in r.references]
        db.flush()
    return report


def load_drugs(db: Session, records: Iterable[DrugRecord], review: Review) -> LoadReport:
    report = LoadReport()
    for r in records:
        d = db.scalar(select(Drug).where(Drug.slug == r.slug))
        if not _may_replace(d, review, report, r.slug):
            continue
        if d is None:
            d = Drug(slug=r.slug)
            db.add(d)
            report.created += 1
        else:
            report.updated += 1
            _clear(db, d, "texts", "references")
        d.generic_name, d.name_hi, d.drug_class, d.atc_code = r.generic_name, r.name_hi, r.drug_class, r.atc_code
        d.rx_required, d.nlem_listed, d.forms = r.rx_required, r.nlem_listed, r.forms
        _stamp(d, review, r.reviewed_on)
        d.search_text = " | ".join(x.lower() for x in [d.generic_name, d.name_hi or "", d.drug_class, r.slug.replace("-", " ")])
        d.texts = [DrugText(language=lang, fields=t.model_dump(exclude_defaults=True)) for lang, t in r.content.items()]
        d.references = [DrugReference(title=x.title, publisher=x.publisher, url=str(x.url)) for x in r.references]
        db.flush()
    return report


def _drugs_by_slug(db: Session) -> dict[str, Drug]:
    return {d.slug: d for d in db.scalars(select(Drug))}


def load_brands(db: Session, records: Iterable[BrandRecord], source: str | None = None) -> LoadReport:
    """Brands always load as unverified: someone must check each against the label or CDSCO approval."""
    report = LoadReport()
    drugs = _drugs_by_slug(db)
    for r in records:
        missing = [slug for slug, _ in r.ingredients if slug not in drugs]
        if missing:
            raise ValueError(f"{r.brand_name}: unknown medicines {missing}; load medicines first")
        b = db.scalar(select(DrugBrand).where(DrugBrand.brand_name == r.brand_name, DrugBrand.strength == r.strength,
                                              DrugBrand.dosage_form == r.dosage_form))
        if b is None:
            b = DrugBrand(brand_name=r.brand_name, strength=r.strength, dosage_form=r.dosage_form)
            db.add(b)
            report.created += 1
        else:
            report.updated += 1
            _clear(db, b, "ingredients")
        b.manufacturer, b.source = r.manufacturer, r.source or source
        b.status, b.verified_by_id, b.verified_at = "unverified", None, None
        b.ingredients = [BrandIngredient(drug_id=drugs[slug].id, strength=st) for slug, st in r.ingredients]
        db.flush()
        for slug, _ in r.ingredients:  # so searching a brand name finds its generics
            d = drugs[slug]
            if r.brand_name.lower() not in d.search_text:
                d.search_text = f"{d.search_text} | {r.brand_name.lower()}"
    return report


def load_interactions(db: Session, records: Iterable[InteractionRecord], review: Review) -> LoadReport:
    report = LoadReport()
    drugs = _drugs_by_slug(db)
    for r in records:
        missing = [s for s in r.drugs if s not in drugs]
        if missing:
            raise ValueError(f"interaction {r.drugs}: unknown medicines {missing}")
        a, b = sorted((drugs[r.drugs[0]].id, drugs[r.drugs[1]].id), key=str)
        x = db.scalar(select(DrugInteraction).where(DrugInteraction.drug_a_id == a, DrugInteraction.drug_b_id == b))
        if not _may_replace(x, review, report, "+".join(r.drugs)):
            continue
        if x is None:
            x = DrugInteraction(drug_a_id=a, drug_b_id=b)
            db.add(x)
            report.created += 1
        else:
            report.updated += 1
        x.severity = r.severity
        x.texts = {lang: t.model_dump(exclude_none=True) for lang, t in r.text.items()}
        x.references = [ref.model_dump(mode="json", exclude_none=True) for ref in r.references]
        _stamp(x, review, None)
        db.flush()
    return report


# ---------------------------------------------------------------- publication checks

def condition_problems(c: Condition) -> list[str]:
    """What stops a condition being published. Empty list means it can be published."""
    en = next((t for t in c.texts if t.language == "en"), None)
    if en is None:
        return ["English content is missing"]
    problems = [f"'{f}' is empty" for f in CONDITION_REQUIRED_FIELDS if f != "name" and not en.fields.get(f)]
    if not c.references:
        problems.append("no references")
    if not c.symptom_links:
        problems.append("no symptoms linked (needed by the symptom checker)")
    return problems


def drug_problems(d: Drug) -> list[str]:
    en = next((t for t in d.texts if t.language == "en"), None)
    if en is None:
        return ["English content is missing"]
    problems = [f"'{f}' is empty" for f in DRUG_REQUIRED_FIELDS if not en.fields.get(f)]
    if not d.references:
        problems.append("no references")
    return problems
