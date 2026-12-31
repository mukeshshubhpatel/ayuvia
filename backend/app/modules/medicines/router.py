"""Medicine information, Indian brands and the interaction checker."""
import itertools
import uuid
from datetime import date, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import or_, select

from app.core.config import get_settings
from app.core.database import as_utc
from app.core.deps import DB
from app.core.pagination import Page, PageParams, page_params, paginate
from app.models.knowledge import (
    DRUG_TEXT_FIELDS,
    SEVERITY_ORDER,
    BrandIngredient,
    Drug,
    DrugBrand,
    DrugInteraction,
)
from app.knowledge.sources.policy import public_code_systems, public_view
from app.knowledge.sources.registry import SOURCES
from app.models.medsources import DrugCode, DrugSourceRecord

router = APIRouter(prefix="/medicines", tags=["medicines"])
Lang = Literal["en", "hi"]
MAX_CHECK_ITEMS = 10
DISCLAIMER = {
    "en": "This check covers common, well-documented interactions in our reviewed database. It is not complete. "
          "Always tell your doctor and pharmacist about every medicine, supplement and herbal product you take.",
    "hi": "यह जाँच हमारे समीक्षित डेटाबेस की आम, प्रमाणित परस्पर क्रियाओं को ही देखती है और पूर्ण नहीं है। "
          "अपनी सभी दवाओं, सप्लीमेंट और जड़ी-बूटियों के बारे में डॉक्टर और फ़ार्मासिस्ट को ज़रूर बताएँ।",
}


def localise(d: Drug, lang: str) -> tuple[dict, list[str]]:
    texts = {t.language: t.fields for t in d.texts}
    en = texts.get("en", {})
    if lang == "en" or lang not in texts:
        return dict(en), []
    fields, fallback = dict(en), []
    for f in DRUG_TEXT_FIELDS:
        if texts[lang].get(f):
            fields[f] = texts[lang][f]
        elif en.get(f):
            fallback.append(f)
    return fields, fallback


class BrandOut(BaseModel):
    id: uuid.UUID
    brand_name: str
    manufacturer: str | None
    dosage_form: str
    strength: str
    status: str
    ingredients: list[dict]


class DrugCard(BaseModel):
    slug: str
    generic_name: str
    name_hi: str | None
    drug_class: str
    rx_required: bool
    summary: str | None
    brand_examples: list[str]


class InteractionBrief(BaseModel):
    with_slug: str
    with_name: str
    severity: str
    effect: str


class Identifier(BaseModel):
    system: str
    code: str
    display: str | None
    url: str | None


class RegulatoryItem(BaseModel):
    jurisdiction: Literal["IN", "US"]
    authority: str
    summary: str
    url: str | None
    checked_on: str


class InfoLink(BaseModel):
    title: str
    url: str
    publisher: str
    kind: str


class Attribution(BaseModel):
    source: str
    text: str
    url: str


class DrugDetail(DrugCard):
    language: str
    fallback_fields: list[str]
    sections: dict[str, list[str]]
    atc_code: str | None
    nlem_listed: bool | None
    forms: list[str]
    brands: list[BrandOut]
    interactions: list[InteractionBrief]
    references: list[dict]
    reviewer_name: str | None
    reviewed_at: datetime | None
    next_review_due: date | None
    # From outside sources, only what a reviewer accepted and the licence allows (app/knowledge/sources/policy.py).
    identifiers: list[Identifier] = []
    regulatory: list[RegulatoryItem] = []
    more_info: list[InfoLink] = []
    attributions: list[Attribution] = []


class LookupItem(BaseModel):
    kind: Literal["drug", "brand"]
    id: str  # drug slug or brand UUID
    label: str
    detail: str
    status: str | None = None


class CheckItem(BaseModel):
    kind: Literal["drug", "brand"]
    id: str


class CheckRequest(BaseModel):
    items: list[CheckItem] = Field(min_length=2, max_length=MAX_CHECK_ITEMS)
    lang: Lang = "en"


class ResolvedItem(BaseModel):
    kind: str
    id: str
    label: str
    ingredients: list[dict]


class InteractionOut(BaseModel):
    severity: str
    drugs: list[dict]
    items: list[str]
    effect: str
    mechanism: str | None
    management: str
    references: list[dict]


class Duplicate(BaseModel):
    drug: dict
    items: list[str]


class CheckResult(BaseModel):
    medicines: list[ResolvedItem]
    interactions: list[InteractionOut]
    duplicates: list[Duplicate]
    pairs_checked: int
    disclaimer: str


def _brand_out(b: DrugBrand) -> BrandOut:
    return BrandOut(id=b.id, brand_name=b.brand_name, manufacturer=b.manufacturer, dosage_form=b.dosage_form,
                    strength=b.strength, status=b.status,
                    ingredients=[{"slug": i.drug.slug, "generic_name": i.drug.generic_name, "strength": i.strength}
                                 for i in b.ingredients])


def _brands_for(db, drug_ids: list[uuid.UUID]) -> dict[uuid.UUID, list[DrugBrand]]:
    out: dict[uuid.UUID, list[DrugBrand]] = {i: [] for i in drug_ids}
    if not drug_ids:
        return out
    rows = db.scalars(select(DrugBrand).join(BrandIngredient).where(BrandIngredient.drug_id.in_(drug_ids))
                      .order_by(DrugBrand.brand_name)).unique().all()
    for b in rows:
        for i in b.ingredients:
            if i.drug_id in out:
                out[i.drug_id].append(b)
    return out


def card(d: Drug, lang: str, brands: list[DrugBrand]) -> DrugCard:
    fields, _ = localise(d, lang)
    return DrugCard(slug=d.slug, generic_name=d.generic_name, name_hi=d.name_hi, drug_class=d.drug_class,
                    rx_required=d.rx_required, summary=fields.get("summary"),
                    brand_examples=[b.brand_name for b in brands if b.status != "withdrawn"][:4])


def published():
    return select(Drug).where(Drug.review_status == "published")


def _interaction_text(x: DrugInteraction, lang: str) -> dict:
    en = x.texts.get("en", {})
    mine = x.texts.get(lang, {})
    return {k: mine.get(k) or en.get(k) for k in ("effect", "mechanism", "management")}


@router.get("", response_model=Page[DrugCard])
def list_medicines(
    db: DB,
    params: Annotated[PageParams, Depends(page_params)],
    lang: Lang = "en",
    q: Annotated[str | None, Query(max_length=100)] = None,
) -> Page[DrugCard]:
    stmt = published()
    if q and q.strip():
        stmt = stmt.where(Drug.search_text.ilike(f"%{q.strip().lower()}%"))
    rows, total = paginate(db, stmt.order_by(Drug.generic_name), params)
    brands = _brands_for(db, [d.id for d in rows])
    return Page(items=[card(d, lang, brands[d.id]) for d in rows], total=total, page=params.page,
                page_size=params.page_size)


@router.get("/lookup", response_model=list[LookupItem])
def lookup(db: DB, q: Annotated[str, Query(min_length=2, max_length=60)]) -> list[LookupItem]:
    """Autocomplete for the interaction checker: generics and brands."""
    like = f"%{q.strip().lower()}%"
    drugs = db.scalars(published().where(or_(Drug.generic_name.ilike(like), Drug.name_hi.ilike(like)))
                       .order_by(Drug.generic_name).limit(8)).all()
    brands = db.scalars(select(DrugBrand).where(DrugBrand.brand_name.ilike(like), DrugBrand.status != "withdrawn")
                        .order_by(DrugBrand.brand_name).limit(8)).unique().all()
    items = [LookupItem(kind="drug", id=d.slug, label=d.generic_name, detail=d.drug_class) for d in drugs]
    items += [LookupItem(kind="brand", id=str(b.id), label=f"{b.brand_name} ({b.strength})",
                         detail=" + ".join(i.drug.generic_name for i in b.ingredients), status=b.status) for b in brands]
    return items


@router.post("/interactions", response_model=CheckResult)
def check_interactions(body: CheckRequest, db: DB) -> CheckResult:
    resolved: list[ResolvedItem] = []
    item_drugs: list[tuple[str, list[Drug]]] = []
    for it in body.items:
        if it.kind == "drug":
            d = db.scalar(published().where(Drug.slug == it.id))
            if d is None:
                raise HTTPException(status.HTTP_404_NOT_FOUND, f"Medicine '{it.id}' not found")
            label, drugs = d.generic_name, [d]
        else:
            try:
                b = db.get(DrugBrand, uuid.UUID(it.id))
            except ValueError:
                b = None
            if b is None:
                raise HTTPException(status.HTTP_404_NOT_FOUND, "Brand not found")
            label, drugs = f"{b.brand_name} ({b.strength})", [i.drug for i in b.ingredients]
        resolved.append(ResolvedItem(kind=it.kind, id=it.id, label=label,
                                     ingredients=[{"slug": d.slug, "generic_name": d.generic_name} for d in drugs]))
        item_drugs.append((label, drugs))

    # Which items contain each generic.
    holders: dict[uuid.UUID, list[str]] = {}
    by_id: dict[uuid.UUID, Drug] = {}
    for label, drugs in item_drugs:
        for d in drugs:
            by_id[d.id] = d
            holders.setdefault(d.id, [])
            if label not in holders[d.id]:
                holders[d.id].append(label)

    duplicates = [Duplicate(drug={"slug": by_id[i].slug, "generic_name": by_id[i].generic_name}, items=labels)
                  for i, labels in holders.items() if len(labels) > 1]

    pairs = [tuple(sorted(p, key=str)) for p in itertools.combinations(holders, 2)]
    found = []
    if pairs:
        ids = list(holders)
        rows = db.scalars(select(DrugInteraction).where(
            DrugInteraction.review_status == "published", DrugInteraction.drug_a_id.in_(ids),
            DrugInteraction.drug_b_id.in_(ids))).all()
        wanted = set(pairs)
        for x in rows:
            if (x.drug_a_id, x.drug_b_id) not in wanted:
                continue
            t = _interaction_text(x, body.lang)
            found.append(InteractionOut(
                severity=x.severity,
                drugs=[{"slug": x.drug_a.slug, "generic_name": x.drug_a.generic_name},
                       {"slug": x.drug_b.slug, "generic_name": x.drug_b.generic_name}],
                items=sorted(set(holders[x.drug_a_id] + holders[x.drug_b_id])),
                effect=t["effect"], mechanism=t["mechanism"], management=t["management"], references=x.references))
    found.sort(key=lambda i: SEVERITY_ORDER.index(i.severity))
    return CheckResult(medicines=resolved, interactions=found, duplicates=duplicates, pairs_checked=len(pairs),
                       disclaimer=DISCLAIMER[body.lang])


CODE_LINKS = {
    "rxnorm": "https://mor.nlm.nih.gov/RxNav/search?searchBy=RXCUI&searchTerm={}",
    "unii": "https://precision.fda.gov/uniisearch/srs/unii/{}",
    "pubchem_cid": "https://pubchem.ncbi.nlm.nih.gov/compound/{}",
}


def _from_sources(db, d: Drug, lang: str) -> dict:
    used: list[str] = []
    systems = public_code_systems()
    identifiers = []
    for c in db.scalars(select(DrugCode).where(DrugCode.drug_id == d.id, DrugCode.status == "verified")
                        .order_by(DrugCode.system, DrugCode.code)).unique():
        if c.system in systems:
            link = CODE_LINKS.get(c.system)
            identifiers.append(Identifier(system=c.system, code=c.code, display=c.display,
                                          url=link.format(c.code) if link else None))
            used.append(c.source_key)
    regulatory, more_info, seen_urls = [], [], set()
    rows = db.scalars(select(DrugSourceRecord).where(DrugSourceRecord.drug_id == d.id, DrugSourceRecord.status == "accepted")
                      .order_by(DrugSourceRecord.jurisdiction, DrugSourceRecord.kind)).unique()
    for r in rows:
        view = public_view(r, lang)
        if view is None:
            continue
        where, item = view
        if where == "regulatory":
            regulatory.append(RegulatoryItem(**item))
        elif item["url"] and item["url"] not in seen_urls and not (
                item["kind"] == "label" and any(m.kind == "label" for m in more_info)):
            seen_urls.add(item["url"])
            more_info.append(InfoLink(**item))
        used.append(r.source_key)
    regulatory.sort(key=lambda x: x.jurisdiction != "IN")  # India first; US is labelled as US
    attributions = [Attribution(source=SOURCES[k].name, text=SOURCES[k].attribution or SOURCES[k].publisher,
                                url=SOURCES[k].homepage) for k in dict.fromkeys(used)]
    return {"identifiers": identifiers, "regulatory": regulatory, "more_info": more_info, "attributions": attributions}


@router.get("/{slug}", response_model=DrugDetail)
def get_medicine(slug: str, db: DB, lang: Lang = "en") -> DrugDetail:
    d = db.scalar(published().where(Drug.slug == slug))
    if d is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Medicine not found")
    brands = _brands_for(db, [d.id])[d.id]
    fields, fallback = localise(d, lang)
    rows = db.scalars(select(DrugInteraction).where(
        DrugInteraction.review_status == "published",
        or_(DrugInteraction.drug_a_id == d.id, DrugInteraction.drug_b_id == d.id))).all()
    interactions = []
    for x in sorted(rows, key=lambda x: SEVERITY_ORDER.index(x.severity)):
        other = x.drug_b if x.drug_a_id == d.id else x.drug_a
        interactions.append(InteractionBrief(with_slug=other.slug, with_name=other.generic_name, severity=x.severity,
                                             effect=_interaction_text(x, lang)["effect"]))
    return DrugDetail(
        **card(d, lang, brands).model_dump(),
        language=lang if any(t.language == lang for t in d.texts) else "en",
        fallback_fields=fallback,
        sections={f: fields[f] for f in DRUG_TEXT_FIELDS if f != "summary" and fields.get(f)},
        # ATC codes are WHO copyright: shown only once AYUVIA holds the licence (AC_ATC_LICENSED).
        atc_code=d.atc_code if get_settings().atc_licensed else None, nlem_listed=d.nlem_listed, forms=d.forms,
        brands=[_brand_out(b) for b in brands], interactions=interactions,
        references=[{"title": r.title, "publisher": r.publisher, "url": r.url} for r in d.references],
        reviewer_name=d.reviewer.full_name if d.reviewer else None,
        reviewed_at=as_utc(d.reviewed_at), next_review_due=d.next_review_due,
        **_from_sources(db, d, lang),
    )
