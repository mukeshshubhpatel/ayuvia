"""Bulk-import knowledge records from a JSON file (a list of records in the standard format).

    python -m app.knowledge.importer conditions path/to/conditions.json [--dry-run] [--replace-published]

Kinds: symptoms, conditions, medicines, brands, interactions. Everything imported is a draft
(brands: unverified) until a reviewer publishes it in the admin console. Records that are already
published are skipped unless --replace-published is given, which sends them back for review.
Only import data you are licensed to use; docs/medical-knowledge-base.md lists sources and terms.
"""
import argparse
import json
import sys
from pathlib import Path

from pydantic import TypeAdapter, ValidationError

from app.core.database import SessionLocal
from app.knowledge import loader
from app.knowledge.schemas import BrandRecord, ConditionRecord, DrugRecord, InteractionRecord, SymptomRecord
from app.models.audit import record_audit

KINDS = {
    "symptoms": SymptomRecord,
    "conditions": ConditionRecord,
    "medicines": DrugRecord,
    "brands": BrandRecord,
    "interactions": InteractionRecord,
}


def main(argv: list[str] | None = None, session_factory=SessionLocal) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("kind", choices=KINDS)
    p.add_argument("file", type=Path)
    p.add_argument("--source", help="where the data came from (stored on each record)")
    p.add_argument("--dry-run", action="store_true", help="validate and roll back")
    p.add_argument("--replace-published", action="store_true")
    args = p.parse_args(argv)

    try:
        raw = json.loads(args.file.read_text(encoding="utf-8"))
        records = TypeAdapter(list[KINDS[args.kind]]).validate_python(raw)
    except (OSError, json.JSONDecodeError) as e:
        print(f"Cannot read {args.file}: {e}", file=sys.stderr)
        return 2
    except ValidationError as e:
        print(f"{args.file} has {e.error_count()} problem(s):\n{e}", file=sys.stderr)
        return 2

    review = loader.Review(status="draft", source=args.source or f"import:{args.file.name}",
                           replace_published=args.replace_published)
    with session_factory() as db:
        try:
            if args.kind == "symptoms":
                report = loader.load_symptoms(db, records)
            elif args.kind == "conditions":
                report = loader.load_conditions(db, records, review)
            elif args.kind == "medicines":
                report = loader.load_drugs(db, records, review)
            elif args.kind == "brands":
                report = loader.load_brands(db, records, review.source)
            else:
                report = loader.load_interactions(db, records, review)
        except ValueError as e:
            db.rollback()
            print(f"Import stopped, nothing saved: {e}", file=sys.stderr)
            return 2
        if args.dry_run:
            db.rollback()
            print(f"Dry run, nothing saved. Would have: {report}")
            return 0
        record_audit(db, actor_id=None, action=f"knowledge.import.{args.kind}", resource_type="knowledge",
                     details={"file": args.file.name, "created": report.created, "updated": report.updated,
                              "skipped": len(report.skipped)})
        db.commit()
    print(f"Imported {args.kind}: {report}. New records are drafts until reviewed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
