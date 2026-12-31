"""Collect facts about our medicines from free outside sources, for reviewers to check.

    python -m app.knowledge.enrich --all
    python -m app.knowledge.enrich --drug paracetamol --drug metformin --sources rxnorm,openfda

Sources run in the integration order ABDM, CDSCO, DailyMed, openFDA, MedlinePlus, RxNorm, except that
RxNorm runs before MedlinePlus because MedlinePlus is looked up by RxCUI. Sources that need a licence
or onboarding (ABDM, WHO ATC, SNOMED CT) and link-only sources (CDSCO) are skipped with a reason.

Everything fetched is stored as a `new` source record or a `suggested` code. Nothing is published:
the medicine pages show a record only after a reviewer accepts it (see app/knowledge/sources/policy.py).
Re-running is safe: unchanged records are left alone, and changed ones go back to `new` for review.
"""
import argparse
import hashlib
import json
import sys
import uuid
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import SessionLocal, utcnow
from app.knowledge.sources import india, us
from app.knowledge.sources.http import SourceClient, SourceError
from app.knowledge.sources.names import names_for
from app.knowledge.sources.registry import SOURCES
from app.models.audit import record_audit
from app.models.knowledge import Drug
from app.models.medsources import DrugCode, DrugSourceRecord, SourceSyncRun

FETCHABLE = ["abdm_drug_registry", "dailymed", "openfda", "rxnorm", "medlineplus", "pubchem"]
RUN_ORDER = ["abdm_drug_registry", "rxnorm", "dailymed", "openfda", "medlineplus", "pubchem"]
NOT_FETCHED = {
    "cdsco": "CDSCO content may not be reproduced without permission. Record approvals with "
             "`python -m app.knowledge.india_import approvals FILE.csv` (reviewer-entered facts with links).",
    "who_atc": "The WHO ATC/DDD index may not be copied for commercial use. Not fetched; set AC_ATC_LICENSED "
               "after buying a licence and enter codes from the licensed file.",
    "snomed_ct": "SNOMED CT needs the NRCeS affiliate licence (free in India). Codes come with ABDM data once "
                 "AC_SNOMED_LICENSED=true.",
}


@dataclass
class Outcome:
    source: str
    outcome: str = "ok"
    created: int = 0
    changed: int = 0
    unchanged: int = 0
    codes_added: int = 0
    messages: list[str] = field(default_factory=list)

    def line(self) -> str:
        msg = f" ({'; '.join(self.messages)})" if self.messages else ""
        return (f"{self.source}: {self.outcome}, {self.created} new, {self.changed} changed, {self.unchanged} unchanged, "
                f"{self.codes_added} codes{msg}")


def content_hash(title: str, url: str | None, data: dict) -> str:
    raw = json.dumps({"title": title, "url": url, "data": data}, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(raw.encode()).hexdigest()


def store(db: Session, drug: Drug, found: us.Found, result: Outcome) -> None:
    now = utcnow()
    if found.source == "snomed_ct" or any(c.system == "snomed_ct" for c in found.codes):
        if not get_settings().snomed_licensed:
            found.codes = [c for c in found.codes if c.system != "snomed_ct"]
            result.messages.append("SNOMED CT codes dropped: no licence recorded")
    for c in found.codes:
        row = db.scalar(select(DrugCode).where(DrugCode.drug_id == drug.id, DrugCode.system == c.system,
                                               DrugCode.code == c.code))
        if row is None:
            db.add(DrugCode(drug_id=drug.id, system=c.system, code=c.code, display=c.display[:300],
                            source_key=found.source, fetched_at=now))
            result.codes_added += 1
        else:
            row.fetched_at = now
    for r in found.records:
        h = content_hash(r.title, r.url, r.data)
        row = db.scalar(select(DrugSourceRecord).where(
            DrugSourceRecord.drug_id == drug.id, DrugSourceRecord.source_key == found.source,
            DrugSourceRecord.kind == r.kind, DrugSourceRecord.external_id == r.external_id[:300]))
        if row is None:
            db.add(DrugSourceRecord(drug_id=drug.id, source_key=found.source, kind=r.kind, external_id=r.external_id[:300],
                                    title=r.title[:400], url=r.url, jurisdiction=r.jurisdiction, data=r.data,
                                    content_hash=h, fetched_at=now, changed_at=now))
            result.created += 1
        elif row.content_hash != h:
            if row.status != "new":
                row.review_note = f"Content changed on {now.date()}; was {row.status}. " + (row.review_note or "")
            row.title, row.url, row.data, row.content_hash = r.title[:400], r.url, r.data, h
            row.fetched_at = row.changed_at = now
            row.status = "new"
            result.changed += 1
        else:
            row.fetched_at = now
            result.unchanged += 1
    if found.note:
        result.messages.append(found.note)


def enrich_drug(db: Session, drug: Drug, sources: list[str], client: SourceClient,
                actor_id: uuid.UUID | None = None) -> list[Outcome]:
    """Fetch the requested sources for one medicine and store what they say. Commits once at the end."""
    names = names_for(drug.slug)
    ctx = us.Context()
    settings = get_settings()
    outcomes = []
    for key in [k for k in RUN_ORDER if k in sources] + [k for k in sources if k in NOT_FETCHED]:
        result = Outcome(key)
        run = SourceSyncRun(drug_id=drug.id, source_key=key, outcome="ok", actor_id=actor_id, started_at=utcnow())
        try:
            if key in NOT_FETCHED:
                result.outcome = "blocked"
                result.messages.append(NOT_FETCHED[key])
            elif key == "abdm_drug_registry":
                reason = india.abdm_ready(settings)
                if reason:
                    result.outcome = "blocked"
                    result.messages.append(reason)
                else:
                    store(db, drug, india.abdm(client, names, ctx, settings, drug.generic_name), result)
            else:
                for fn in us.CONNECTORS[key]:
                    store(db, drug, fn(client, names, ctx), result)
        except SourceError as e:
            result.outcome = "error"
            result.messages.append(str(e))
        if result.outcome == "ok" and not (result.created or result.changed or result.unchanged or result.codes_added):
            result.outcome = "nothing_found"
        run.outcome, run.finished_at = result.outcome, utcnow()
        run.created, run.changed, run.unchanged = result.created, result.changed, result.unchanged
        run.message = "; ".join(result.messages)[:2000] or None
        db.add(run)
        outcomes.append(result)
    record_audit(db, actor_id=actor_id, action="knowledge.sources.fetch", resource_type="medicine", resource_id=drug.id,
                 details={"slug": drug.slug, "results": {o.source: o.outcome for o in outcomes},
                          "new": sum(o.created for o in outcomes), "changed": sum(o.changed for o in outcomes)})
    db.commit()
    return outcomes


def parse_sources(text: str | None) -> list[str]:
    if not text:
        return list(FETCHABLE)
    keys = [k.strip() for k in text.split(",") if k.strip()]
    unknown = [k for k in keys if k not in SOURCES]
    if unknown:
        raise ValueError(f"Unknown sources: {', '.join(unknown)}. Known: {', '.join(SOURCES)}")
    return keys


def main(argv: list[str] | None = None, session_factory=SessionLocal, client: SourceClient | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    who = p.add_mutually_exclusive_group(required=True)
    who.add_argument("--drug", action="append", help="medicine slug; repeat for several")
    who.add_argument("--all", action="store_true", help="every medicine in the database")
    p.add_argument("--sources", help=f"comma-separated, default: {','.join(FETCHABLE)}")
    args = p.parse_args(argv)
    try:
        sources = parse_sources(args.sources)
    except ValueError as e:
        print(e, file=sys.stderr)
        return 2

    own_client = client is None
    client = client or SourceClient(openfda_api_key=get_settings().openfda_api_key)
    try:
        with session_factory() as db:
            stmt = select(Drug).order_by(Drug.slug)
            if args.drug:
                stmt = stmt.where(Drug.slug.in_(args.drug))
            drugs = db.scalars(stmt).unique().all()
            missing = set(args.drug or []) - {d.slug for d in drugs}
            if missing:
                print(f"Unknown medicines: {', '.join(sorted(missing))}", file=sys.stderr)
                return 2
            for d in drugs:
                print(f"\n{d.slug}")
                for o in enrich_drug(db, d, sources, client):
                    print("  " + o.line())
    finally:
        if own_client:
            client.close()
    print("\nNothing was published. Review the new records in the admin console (Source evidence).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
