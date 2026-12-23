"""Compact builders for the seed knowledge files."""
from datetime import date

from app.knowledge.schemas import ConditionRecord, DrugRecord, InteractionRecord

REVIEWED_ON = date(2026, 12, 22)
MONSOON = [6, 7, 8, 9, 10, 11]
SUMMER = [3, 4, 5, 6]


def ref(title: str, publisher: str, url: str) -> dict:
    return {"title": title, "publisher": publisher, "url": url}


WHO = "World Health Organization"
NLM = "U.S. National Library of Medicine (MedlinePlus)"
MOHFW = "Ministry of Health and Family Welfare, Government of India"


def condition(slug: str, *, icd10: str, system: str, specialty: str, urgency: str, en: dict, hi: dict,
              symptoms: list[tuple], refs: list[dict], prevalence: str = "common", **kw) -> ConditionRecord:
    """symptoms: (code, weight) or (code, weight, flags) where flags holds 'k' (key) and/or 'w' (warning)."""
    links = []
    for s in symptoms:
        code, weight, flags = (s + ("",))[:3]
        links.append({"code": code, "weight": weight, "key": "k" in flags, "warning": "w" in flags})
    return ConditionRecord(slug=slug, icd10=icd10, body_system=system, specialty=specialty, urgency=urgency,
                           prevalence=prevalence, content={"en": en, "hi": hi}, symptoms=links, references=refs,
                           reviewed_on=REVIEWED_ON, **kw)


def drug(slug: str, generic: str, hi_name: str, cls: str, *, en: dict, hi: dict | None = None, refs: list[dict],
         **kw) -> DrugRecord:
    content = {"en": en}
    if hi:
        content["hi"] = hi
    return DrugRecord(slug=slug, generic_name=generic, name_hi=hi_name, drug_class=cls, content=content,
                      references=refs, reviewed_on=REVIEWED_ON, **kw)


def interaction(a: str, b: str, severity: str, effect: str, management: str, *, mechanism: str | None = None,
                hi: tuple[str, str] | None = None, refs: list[dict]) -> InteractionRecord:
    text = {"en": {"effect": effect, "management": management, "mechanism": mechanism}}
    if hi:
        text["hi"] = {"effect": hi[0], "management": hi[1]}
    return InteractionRecord(drugs=(a, b), severity=severity, text=text, references=refs)
