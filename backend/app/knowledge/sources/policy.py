"""What the public may see from outside sources. One place, so the rules are easy to check.

Rules (from the licence review in registry.py and the clinical safety rules for AYUVIA):
- Only records a reviewer accepted, and only codes a reviewer verified.
- Adverse-event reports (FAERS) are never public: a report is not a confirmed side effect.
- US recalls are for reviewers: they concern specific US product lots, not medicines sold in India.
- Label text is never shown: patients read our own reviewed wording, with a link to the label.
- Link-only sources (MedlinePlus, CDSCO) show a title and a link, or wording the reviewer wrote.
- A US approval is always labelled as American and never presented as approval in India.
- Sources that need a licence show nothing until settings say the licence is held.
"""
from app.core.config import get_settings
from app.knowledge.sources.registry import SOURCES

REVIEWER_ONLY_KINDS = {"adverse_event_summary", "recall", "terminology", "chemistry"}
PUBLIC_CODE_SYSTEMS = {"rxnorm", "unii", "pubchem_cid", "abdm"}

US_NOT_INDIA = {
    "en": "A US approval does not mean the medicine is approved in India.",
    "hi": "अमेरिका में मंज़ूरी का मतलब यह नहीं कि यह दवा भारत में स्वीकृत है।",
}


def licence_held(source_key: str) -> bool:
    s = get_settings()
    if source_key == "who_atc":
        return s.atc_licensed
    if source_key == "snomed_ct":
        return s.snomed_licensed
    if source_key == "abdm_drug_registry":
        # Records only arrive through an onboarded ABDM account or an ABDM export, both under ABDM terms.
        return True
    return SOURCES[source_key].reuse != "licence"


def public_code_systems() -> set[str]:
    systems = set(PUBLIC_CODE_SYSTEMS)
    if get_settings().snomed_licensed:
        systems.add("snomed_ct")
    return systems


def _us_approval_summary(data: dict, lang: str) -> str:
    year = (data.get("earliest_approval") or "")[:4]
    n = data.get("applications") or 0
    if lang == "hi":
        text = f"अमेरिकी FDA के रिकॉर्ड में {n} आवेदन" + (f", पहली मंज़ूरी {year} में" if year else "") + "।"
    else:
        text = f"{n} US FDA application{'s' if n != 1 else ''} on record" + (f", first approved in {year}" if year else "") + "."
    return f"{text} {US_NOT_INDIA[lang]}"


def public_view(rec, lang: str) -> tuple[str, dict] | None:
    """Return ("regulatory" | "more_info", item) for an accepted record, or None if it stays private."""
    if rec.status != "accepted" or rec.kind in REVIEWER_ONLY_KINDS or not licence_held(rec.source_key):
        return None
    src = SOURCES[rec.source_key]
    mine = (rec.public_summary or {}).get(lang) or (rec.public_summary or {}).get("en")
    if rec.kind == "approval" and rec.source_key == "openfda":
        return "regulatory", {"jurisdiction": "US", "authority": "U.S. Food and Drug Administration",
                              "summary": mine or _us_approval_summary(rec.data, lang), "url": rec.url,
                              "checked_on": rec.fetched_at.date().isoformat()}
    if rec.kind in {"approval", "registry_entry", "safety_notice"} and rec.jurisdiction == "IN":
        if not mine:
            return None  # India sources are link-only or licensed: show only the reviewer's own wording
        return "regulatory", {"jurisdiction": "IN", "authority": src.publisher, "summary": mine, "url": rec.url,
                              "checked_on": rec.fetched_at.date().isoformat()}
    if rec.kind in {"label", "label_list"}:
        title = {"en": "US prescribing information (DailyMed)", "hi": "अमेरिकी दवा लेबल (DailyMed)"}[lang]
        return "more_info", {"title": title, "url": rec.url, "publisher": "DailyMed, U.S. National Library of Medicine",
                             "kind": "label"}
    if rec.kind == "patient_info_link":
        return "more_info", {"title": rec.title, "url": rec.url, "publisher": src.publisher, "kind": "patient_leaflet"}
    return None
