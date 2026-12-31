"""Import Indian medicine data that a person has gathered: CDSCO approval facts and ABDM Drug Registry exports.

    python -m app.knowledge.india_import approvals approvals.csv [--dry-run]
    python -m app.knowledge.india_import abdm abdm_export.csv [--dry-run]

approvals.csv (source: CDSCO, reviewer-entered; CDSCO text is never copied):
    drug, kind, title, url, summary_en, summary_hi, document_date
    - drug: our medicine slug, e.g. paracetamol
    - kind: approval | safety_notice
    - title: the document's name, e.g. "List of new drugs approved in 2025"
    - url: the CDSCO document or page (https)
    - summary_en / summary_hi: one or two sentences in the reviewer's own words, shown to patients once accepted
    - document_date: YYYY-MM-DD, optional

abdm_export.csv (source: ABDM Drug Registry, for onboarded integrators under ABDM terms):
    brand_name, manufacturer, dosage_form, strength, ingredients, abdm_code, snomed_code, source_url
    - ingredients: "paracetamol:650 mg", or "paracetamol:325 mg; ibuprofen:400 mg" for a combination (our slugs)
    - a row with no brand_name is a generic: abdm_code is stored as a suggested code for that medicine
    - snomed_code is kept only when AC_SNOMED_LICENSED=true

Brands load as `unverified`, records as `new`, codes as `suggested`. A reviewer checks each one.
"""
import argparse
import csv
import re
import sys
from datetime import date
from pathlib import Path

from sqlalchemy import select

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.knowledge import loader
from app.knowledge.enrich import Outcome, store
from app.knowledge.schemas import BrandRecord
from app.knowledge.sources.us import Code, Found, Record
from app.models.audit import record_audit
from app.models.knowledge import Drug
from app.models.medsources import DrugSourceRecord

APPROVAL_COLUMNS = {"drug", "kind", "title", "url", "summary_en"}
ABDM_COLUMNS = {"brand_name", "dosage_form", "strength", "ingredients", "abdm_code"}


def _rows(path: Path, required: set[str]) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{path.name} is missing columns: {', '.join(sorted(missing))}")
        return [{k: (v or "").strip() for k, v in row.items() if k} for row in reader]


def _ingredients(text: str) -> list[tuple[str, str | None]]:
    out = []
    for part in filter(None, (p.strip() for p in text.split(";"))):
        slug, _, strength = part.partition(":")
        out.append((slug.strip(), strength.strip() or None))
    if not out:
        raise ValueError("no ingredients")
    return out


def import_approvals(db, rows: list[dict]) -> Outcome:
    result = Outcome("cdsco")
    drugs = {d.slug: d for d in db.scalars(select(Drug)).unique()}
    for i, row in enumerate(rows, start=2):
        where = f"row {i}"
        d = drugs.get(row["drug"])
        if d is None:
            raise ValueError(f"{where}: unknown medicine '{row['drug']}'")
        if row["kind"] not in {"approval", "safety_notice"}:
            raise ValueError(f"{where}: kind must be approval or safety_notice")
        if not row["url"].startswith("https://"):
            raise ValueError(f"{where}: url must be an https link to the source document")
        if len(row["summary_en"]) < 20:
            raise ValueError(f"{where}: summary_en must be a sentence in your own words")
        if row.get("document_date"):
            date.fromisoformat(row["document_date"])
        summary = {"en": row["summary_en"]} | ({"hi": row["summary_hi"]} if row.get("summary_hi") else {})
        rec = Record(kind=row["kind"], external_id=row["url"], title=row["title"], url=row["url"], jurisdiction="IN",
                     data={"document_date": row.get("document_date") or None, "entered_by": "reviewer (CSV)",
                           "summary": summary})
        store(db, d, Found("cdsco", records=[rec]), result)
        db.flush()
        # The reviewer's own wording is what patients see; the CDSCO text is not copied.
        row_obj = db.scalar(select(DrugSourceRecord).where(DrugSourceRecord.drug_id == d.id,
                                                           DrugSourceRecord.source_key == "cdsco",
                                                           DrugSourceRecord.external_id == row["url"][:300],
                                                           DrugSourceRecord.kind == row["kind"]))
        row_obj.public_summary = summary
    return result


def import_abdm(db, rows: list[dict]) -> tuple[Outcome, loader.LoadReport]:
    result = Outcome("abdm_drug_registry")
    keep_snomed = get_settings().snomed_licensed
    drugs = {d.slug: d for d in db.scalars(select(Drug)).unique()}
    brands = []
    for i, row in enumerate(rows, start=2):
        where = f"row {i}"
        try:
            ingredients = _ingredients(row["ingredients"])
        except ValueError as e:
            raise ValueError(f"{where}: {e}") from e
        unknown = [s for s, _ in ingredients if s not in drugs]
        if unknown:
            raise ValueError(f"{where}: unknown medicines {unknown}; add them first")
        if not re.fullmatch(r"[A-Za-z0-9._:-]{1,80}", row["abdm_code"]):
            raise ValueError(f"{where}: abdm_code looks wrong: '{row['abdm_code']}'")
        snomed = row.get("snomed_code") if keep_snomed else None
        if not row["brand_name"]:
            if len(ingredients) != 1:
                raise ValueError(f"{where}: a generic row needs exactly one ingredient")
            codes = [Code("abdm", row["abdm_code"], drugs[ingredients[0][0]].generic_name)]
            if snomed:
                codes.append(Code("snomed_ct", snomed, drugs[ingredients[0][0]].generic_name))
            store(db, drugs[ingredients[0][0]], Found("abdm_drug_registry", codes=codes), result)
            continue
        brands.append(BrandRecord(brand_name=row["brand_name"], manufacturer=row.get("manufacturer") or None,
                                  dosage_form=row["dosage_form"], strength=row["strength"], ingredients=ingredients,
                                  source=f"ABDM Drug Registry {row['abdm_code']}"))
        rec = Record(kind="registry_entry", external_id=f"abdm:{row['abdm_code']}",
                     title=f"ABDM Drug Registry: {row['brand_name']} {row['strength']}", url=row.get("source_url") or None,
                     jurisdiction="IN", data={k: row.get(k) for k in ("brand_name", "manufacturer", "dosage_form",
                                                                     "strength", "ingredients", "abdm_code")}
                     | ({"snomed_code": snomed} if snomed else {}))
        for slug, _ in ingredients:
            store(db, drugs[slug], Found("abdm_drug_registry", records=[rec]), result)
    report = loader.load_brands(db, brands, "ABDM Drug Registry")
    dropped = sum(1 for r in rows if r.get("snomed_code"))
    if dropped and not keep_snomed:
        result.messages.append(f"{dropped} SNOMED CT codes dropped: AC_SNOMED_LICENSED is not set")
    return result, report


def main(argv: list[str] | None = None, session_factory=SessionLocal) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("kind", choices=["approvals", "abdm"])
    p.add_argument("file", type=Path)
    p.add_argument("--dry-run", action="store_true", help="check the file and roll back")
    args = p.parse_args(argv)
    with session_factory() as db:
        try:
            if args.kind == "approvals":
                result = import_approvals(db, _rows(args.file, APPROVAL_COLUMNS))
                summary = result.line()
            else:
                result, report = import_abdm(db, _rows(args.file, ABDM_COLUMNS))
                summary = f"{result.line()}; brands: {report}"
        except (OSError, ValueError) as e:
            db.rollback()
            print(f"Import stopped, nothing saved: {e}", file=sys.stderr)
            return 2
        if args.dry_run:
            db.rollback()
            print(f"Dry run, nothing saved. Would have: {summary}")
            return 0
        record_audit(db, actor_id=None, action=f"knowledge.import.india.{args.kind}", resource_type="knowledge",
                     details={"file": args.file.name, "result": summary})
        db.commit()
    print(f"Imported: {summary}. Everything waits for review.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
