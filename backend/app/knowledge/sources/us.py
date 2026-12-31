"""Connectors for free US and international sources: RxNorm, openFDA, DailyMed, MedlinePlus Connect, PubChem.

Each connector returns a `Found` with identifier codes and source records. Nothing here writes to the
database or decides what patients see; app/knowledge/enrich.py stores the results as unreviewed, and the
public API shows only what a reviewer accepted and the source's licence allows (see registry.py).
"""
import re
from urllib.parse import quote
from dataclasses import dataclass, field

from app.knowledge.sources.http import SourceClient
from app.knowledge.sources.names import Names, ingredient_set

RXNAV = "https://rxnav.nlm.nih.gov/REST"
OPENFDA = "https://api.fda.gov/drug"
DAILYMED = "https://dailymed.nlm.nih.gov/dailymed/services/v2"
DAILYMED_SETID = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid={}"
MEDLINEPLUS = "https://connect.medlineplus.gov/service"
PUBCHEM = "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/{}/property/MolecularFormula,MolecularWeight,InChIKey/JSON"
PUBCHEM_PAGE = "https://pubchem.ncbi.nlm.nih.gov/compound/{}"
RXNORM_CODE_SYSTEM = "2.16.840.1.113883.6.88"

# Label sections kept for reviewers (openFDA field names). Each is cut to MAX_SECTION characters.
LABEL_SECTIONS = (
    "boxed_warning", "indications_and_usage", "dosage_and_administration", "dosage_forms_and_strengths",
    "contraindications", "warnings_and_cautions", "warnings", "precautions", "adverse_reactions", "drug_interactions",
    "use_in_specific_populations", "pregnancy", "overdosage", "do_not_use", "ask_doctor", "stop_use",
)
MAX_SECTION = 4000
MAX_CLINICAL_DRUGS = 40


@dataclass
class Code:
    system: str   # rxnorm | unii | pubchem_cid | inchikey | snomed_ct | abdm
    code: str
    display: str


@dataclass
class Record:
    kind: str     # terminology | label | label_list | approval | recall | adverse_event_summary | patient_info_link | chemistry
    external_id: str
    title: str
    url: str | None
    jurisdiction: str
    data: dict


@dataclass
class Found:
    source: str
    codes: list[Code] = field(default_factory=list)
    records: list[Record] = field(default_factory=list)
    note: str | None = None   # why nothing was found, for the run log


@dataclass
class Context:
    """What earlier connectors learned, for later ones (RxNorm runs first)."""
    rxcui: str | None = None
    fda_generic_names: list[str] = field(default_factory=list)   # exact openFDA generic_name values


def _quote(s: str) -> str:
    return '"' + s.replace('"', "") + '"'


def _cut(texts: list[str] | None) -> str | None:
    if not texts:
        return None
    t = re.sub(r"\s+", " ", " ".join(texts)).strip()
    return t if len(t) <= MAX_SECTION else t[:MAX_SECTION].rsplit(" ", 1)[0] + " …"


# ---------------------------------------------------------------- RxNorm

def rxnorm(client: SourceClient, names: Names, ctx: Context) -> Found:
    out = Found("rxnorm")
    if not names.rxnorm_name:
        out.note = "No single RxNorm concept for this medicine"
        return out
    ids = (client.get_json(f"{RXNAV}/rxcui.json", {"name": names.rxnorm_name, "search": 2}) or {}) \
        .get("idGroup", {}).get("rxnormId") or []
    if not ids:
        out.note = f"RxNorm has no concept named '{names.rxnorm_name}'"
        return out
    rxcui = ids[0]
    props = (client.get_json(f"{RXNAV}/rxcui/{rxcui}/properties.json") or {}).get("properties") or {}
    related = client.get_json(f"{RXNAV}/rxcui/{rxcui}/related.json", {"tty": "SCD"}) or {}
    drugs = []
    for group in related.get("relatedGroup", {}).get("conceptGroup") or []:
        for c in group.get("conceptProperties") or []:
            # Keep products made of exactly these ingredients ("a 5 MG / b 10 MG Oral Tablet" has two).
            if c.get("name", "").count(" / ") == len(names.us_ingredients) - 1:
                drugs.append({"rxcui": c["rxcui"], "name": c["name"]})
    drugs.sort(key=lambda c: c["name"])
    ctx.rxcui = rxcui
    name = props.get("name") or names.rxnorm_name
    out.codes.append(Code("rxnorm", rxcui, name))
    out.records.append(Record(
        kind="terminology", external_id=f"rxcui:{rxcui}", title=f"RxNorm concept {rxcui}: {name}",
        url=f"https://mor.nlm.nih.gov/RxNav/search?searchBy=RXCUI&searchTerm={rxcui}", jurisdiction="US",
        data={"rxcui": rxcui, "name": name, "tty": props.get("tty"), "clinical_drugs": drugs[:MAX_CLINICAL_DRUGS],
              "clinical_drug_count": len(drugs)},
    ))
    return out


# ---------------------------------------------------------------- openFDA

def _fda_search(field_: str, names: Names) -> str:
    return " AND ".join(f"{field_}:{_quote(n)}" for n in names.us_ingredients)


def _matches(generic_names: list[str] | None, names: Names) -> bool:
    return any(ingredient_set(g) == names.us_set for g in generic_names or [])


def openfda_label(client: SourceClient, names: Names, ctx: Context) -> Found:
    out = Found("openfda")
    if not names.us_marketed:
        out.note = names.notes or "Not marketed in the US"
        return out
    body = client.get_json(f"{OPENFDA}/label.json", {"search": _fda_search("openfda.generic_name", names), "limit": 100})
    results = [r for r in (body or {}).get("results", []) if _matches(r.get("openfda", {}).get("generic_name"), names)]
    if not results:
        out.note = "No US label for this ingredient set"
        return out
    exact = sorted({g for r in results for g in r["openfda"].get("generic_name", []) if ingredient_set(g) == names.us_set})
    ctx.fda_generic_names = exact
    # Prefer a prescription label (fuller clinical sections), newest first.
    results.sort(key=lambda r: ("PRESCRIPTION" in " ".join(r["openfda"].get("product_type", [])), r.get("effective_time", "")),
                 reverse=True)
    r = results[0]
    of = r["openfda"]
    set_id = r.get("set_id") or (of.get("spl_set_id") or [None])[0]
    for u in sorted(set(of.get("unii", []))):
        out.codes.append(Code("unii", u, ", ".join(exact)))
    out.records.append(Record(
        kind="label", external_id=f"spl:{set_id}",
        title=f"US label: {', '.join(of.get('brand_name', [])[:1]) or exact[0]} ({', '.join(of.get('manufacturer_name', [])[:1])})",
        url=DAILYMED_SETID.format(set_id) if set_id else None, jurisdiction="US",
        data={
            "set_id": set_id, "effective_time": r.get("effective_time"), "version": r.get("version"),
            "brand_name": of.get("brand_name", []), "generic_name": of.get("generic_name", []),
            "manufacturer_name": of.get("manufacturer_name", []), "product_type": of.get("product_type", []),
            "route": of.get("route", []), "substance_name": of.get("substance_name", []),
            "labels_found": len(results),
            "sections": {s: t for s in LABEL_SECTIONS if (t := _cut(r.get(s)))},
        },
    ))
    return out


def openfda_approvals(client: SourceClient, names: Names, ctx: Context) -> Found:
    out = Found("openfda")
    if not names.us_marketed:
        return out
    body = client.get_json(f"{OPENFDA}/drugsfda.json", {"search": _fda_search("openfda.generic_name", names), "limit": 100})
    apps = []
    for a in (body or {}).get("results", []):
        products = [p for p in a.get("products", [])
                    if ingredient_set(" and ".join(i.get("name", "") for i in p.get("active_ingredients", []))) == names.us_set]
        if not products:
            continue
        orig = [s for s in a.get("submissions", []) if s.get("submission_type") == "ORIG" and s.get("submission_status") == "AP"]
        apps.append({
            "application_number": a.get("application_number"), "sponsor_name": a.get("sponsor_name"),
            "first_approved": min((s.get("submission_status_date") for s in orig if s.get("submission_status_date")), default=None),
            "brand_names": sorted({p.get("brand_name") for p in products if p.get("brand_name")}),
            "dosage_forms": sorted({p.get("dosage_form") for p in products if p.get("dosage_form")}),
            "routes": sorted({p.get("route") for p in products if p.get("route")}),
            "marketing_status": sorted({p.get("marketing_status") for p in products if p.get("marketing_status")}),
        })
    if not apps:
        out.note = "No FDA application found"
        return out
    apps.sort(key=lambda a: (not (a["application_number"] or "").startswith(("NDA", "BLA")), a["first_approved"] or "9"))
    first = min((a["first_approved"] for a in apps if a["first_approved"]), default=None)
    key = "+".join(sorted(names.us_set))
    out.records.append(Record(
        kind="approval", external_id=f"drugsfda:{key}", title=f"US FDA applications for {' and '.join(names.us_ingredients)}",
        url="https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm", jurisdiction="US",
        data={"applications": len(apps), "applications_searched": ((body or {}).get("meta") or {}).get("results", {}).get("total"),
              "earliest_approval": first,
              "originator": apps[0], "examples": apps[:8],
              "dosage_forms": sorted({f for a in apps for f in a["dosage_forms"]}),
              "routes": sorted({r for a in apps for r in a["routes"]})},
    ))
    return out


def openfda_recalls(client: SourceClient, names: Names, ctx: Context) -> Found:
    out = Found("openfda")
    if not names.us_marketed:
        return out
    body = client.get_json(f"{OPENFDA}/enforcement.json", {"search": _fda_search("openfda.generic_name", names),
                                                          "sort": "report_date:desc", "limit": 50})
    rows = [r for r in (body or {}).get("results", []) if _matches(r.get("openfda", {}).get("generic_name"), names)]
    if not rows:
        out.note = "No US recalls on record in openFDA"
        return out
    key = "+".join(sorted(names.us_set))
    out.records.append(Record(
        kind="recall", external_id=f"enforcement:{key}", title=f"US recalls involving {' and '.join(names.us_ingredients)}",
        url="https://www.fda.gov/safety/recalls-market-withdrawals-safety-alerts", jurisdiction="US",
        data={"recalls_in_sample": len(rows), "recent": [{
            "recall_number": r.get("recall_number"), "classification": r.get("classification"), "status": r.get("status"),
            "report_date": r.get("report_date"), "recalling_firm": r.get("recalling_firm"),
            "reason_for_recall": (r.get("reason_for_recall") or "")[:500],
            "product_description": (r.get("product_description") or "")[:300],
        } for r in rows[:10]]},
    ))
    return out


ADVERSE_EVENT_CAVEAT = ("FAERS reports are voluntary and unverified. A report does not mean the medicine caused the "
                        "reaction, and counts depend on how widely a medicine is used. For reviewers only; never shown "
                        "to patients as side effects.")


def openfda_adverse_events(client: SourceClient, names: Names, ctx: Context) -> Found:
    out = Found("openfda")
    if not names.us_marketed or not ctx.fda_generic_names:
        return out
    search = " OR ".join(f"patient.drug.openfda.generic_name.exact:{_quote(g)}" for g in ctx.fda_generic_names)
    body = client.get_json(f"{OPENFDA}/event.json", {"search": search, "count": "patient.reaction.reactionmeddrapt.exact",
                                                     "limit": 15})
    terms = [{"term": r["term"], "reports": r["count"]} for r in (body or {}).get("results", [])]
    if not terms:
        return out
    key = "+".join(sorted(names.us_set))
    out.records.append(Record(
        kind="adverse_event_summary", external_id=f"faers:{key}", title=f"FAERS: most reported reactions ({', '.join(ctx.fda_generic_names)})",
        url="https://open.fda.gov/data/faers/", jurisdiction="US",
        data={"top_reported_reactions": terms, "caveat": ADVERSE_EVENT_CAVEAT,
              "terminology_note": "Reaction terms are MedDRA preferred terms as published by openFDA."},
    ))
    return out


# ---------------------------------------------------------------- DailyMed

FORM_WORDS = {
    "tablet", "tablets", "capsule", "capsules", "injection", "solution", "suspension", "syrup", "elixir", "liquid",
    "cream", "ointment", "gel", "lotion", "shampoo", "powder", "granule", "granules", "kit", "spray", "aerosol",
    "inhalant", "inhalation", "patch", "film", "suppository", "concentrate", "lozenge", "for", "oral", "kit,",
    "tablet,", "capsule,", "injection,", "solution,", "suspension,", "powder,", "drops", "emulsion", "foam",
}


def _title_ingredients(title: str) -> frozenset[str]:
    """'GLUCOPHAGE (METFORMIN HYDROCHLORIDE) tablet [Bristol]' -> {'metformin'};
    'TELMISARTAN TABLET [NUCARE]' -> {'telmisartan'}."""
    head = title.split(" [", 1)[0]
    inner = re.search(r"\(([^)]*)\)", head)
    if inner:
        return ingredient_set(inner.group(1))
    words = []
    for w in head.split():
        if w.lower() in FORM_WORDS:
            break
        words.append(w)
    return ingredient_set(" ".join(words))


def dailymed(client: SourceClient, names: Names, ctx: Context) -> Found:
    out = Found("dailymed")
    if not names.us_marketed:
        out.note = names.notes or "Not marketed in the US"
        return out
    body = client.get_json(f"{DAILYMED}/spls.json", {"drug_name": " ".join(names.us_ingredients), "pagesize": 50})
    labels = [s for s in (body or {}).get("data", []) if _title_ingredients(s.get("title", "")) == names.us_set]
    if not labels:
        out.note = "No matching DailyMed labels"
        return out
    key = "+".join(sorted(names.us_set))
    out.records.append(Record(
        kind="label_list", external_id=f"dailymed:{key}", title=f"DailyMed labels for {' and '.join(names.us_ingredients)}",
        url=f"https://dailymed.nlm.nih.gov/dailymed/search.cfm?query={'+'.join(names.us_ingredients)}", jurisdiction="US",
        data={"labels_in_sample": len(labels), "labels": [
            {"setid": s["setid"], "title": s.get("title"), "published_date": s.get("published_date"),
             "url": DAILYMED_SETID.format(s["setid"])} for s in labels[:8]]},
    ))
    return out


# ---------------------------------------------------------------- MedlinePlus Connect (link only)

def medlineplus(client: SourceClient, names: Names, ctx: Context) -> Found:
    out = Found("medlineplus")
    if not ctx.rxcui:
        out.note = "Needs an RxCUI"
        return out
    body = client.get_json(MEDLINEPLUS, {"mainSearchCriteria.v.cs": RXNORM_CODE_SYSTEM, "mainSearchCriteria.v.c": ctx.rxcui,
                                         "knowledgeResponseType": "application/json"})
    for e in ((body or {}).get("feed") or {}).get("entry") or []:
        title = (e.get("title") or {}).get("_value")
        href = next((link.get("href") for link in e.get("link") or [] if link.get("href")), None)
        if title and href:
            # Title and address only: the leaflet text is ASHP copyright and is never stored.
            out.records.append(Record(kind="patient_info_link", external_id=href, title=title, url=href,
                                      jurisdiction="US", data={"publisher": "MedlinePlus (U.S. National Library of Medicine)"}))
    if not out.records:
        out.note = "No MedlinePlus drug page for this RxCUI"
    return out


# ---------------------------------------------------------------- PubChem

def pubchem(client: SourceClient, names: Names, ctx: Context) -> Found:
    out = Found("pubchem")
    if not names.chemical:
        out.note = names.notes or "No single compound"
        return out
    for chem in names.chemical:
        body = client.get_json(PUBCHEM.format(quote(chem)))
        props = ((body or {}).get("PropertyTable") or {}).get("Properties") or []
        if not props:
            continue
        p = props[0]
        cid = str(p["CID"])
        out.codes.append(Code("pubchem_cid", cid, chem))
        if p.get("InChIKey"):
            out.codes.append(Code("inchikey", p["InChIKey"], chem))
        out.records.append(Record(
            kind="chemistry", external_id=f"cid:{cid}", title=f"PubChem compound {cid}: {chem}",
            url=PUBCHEM_PAGE.format(cid), jurisdiction="INTL",
            data={"cid": cid, "name": chem, "molecular_formula": p.get("MolecularFormula"),
                  "molecular_weight": p.get("MolecularWeight"), "inchikey": p.get("InChIKey")},
        ))
    if not out.records:
        out.note = "Not found in PubChem"
    return out


# Order matters: RxNorm and the openFDA label fill the context used later.
CONNECTORS = {
    "rxnorm": [rxnorm],
    "openfda": [openfda_label, openfda_approvals, openfda_recalls, openfda_adverse_events],
    "dailymed": [dailymed],
    "medlineplus": [medlineplus],
    "pubchem": [pubchem],
}
DEFAULT_ORDER = ["rxnorm", "openfda", "dailymed", "medlineplus", "pubchem"]
