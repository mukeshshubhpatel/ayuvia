"""Load the starter knowledge base:  python -m app.knowledge.seed

Safe to run again: records are updated in place. Conditions, medicines and interactions are marked
published under the demo reviewer account (a placeholder until real clinical review); brands stay
unverified.
"""
import sys

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.knowledge import loader
from app.knowledge.data.conditions_chronic import CONDITIONS as CHRONIC
from app.knowledge.data.conditions_infections import CONDITIONS as INFECTIONS
from app.knowledge.data.medicines import BRANDS, DRUGS, INTERACTIONS
from app.knowledge.data.symptoms import SYMPTOMS
from app.models.audit import record_audit
from app.models.identity import Role, User, UserRole

CONDITIONS = INFECTIONS + CHRONIC
SOURCE = "seed:starter-knowledge-base"


def _reviewer_id(db: Session):
    return db.scalar(select(User.id).join(UserRole).where(UserRole.role == Role.content_reviewer.value).limit(1))


def seed_knowledge(db: Session) -> str:
    review = loader.Review(status="published", reviewer_id=_reviewer_id(db), source=SOURCE, replace_published=True)
    loader.load_symptoms(db, SYMPTOMS)
    loader.load_conditions(db, CONDITIONS, review)
    loader.load_drugs(db, DRUGS, review)
    loader.load_brands(db, BRANDS, SOURCE)
    loader.load_interactions(db, INTERACTIONS, review)
    record_audit(db, actor_id=None, action="knowledge.seed", resource_type="knowledge",
                 details={"symptoms": len(SYMPTOMS), "conditions": len(CONDITIONS), "medicines": len(DRUGS),
                          "brands": len(BRANDS), "interactions": len(INTERACTIONS)})
    return (f"{len(SYMPTOMS)} symptoms, {len(CONDITIONS)} conditions, {len(DRUGS)} medicines, "
            f"{len(BRANDS)} brands, {len(INTERACTIONS)} interactions")


if __name__ == "__main__":
    if get_settings().environment == "production":
        sys.exit("Refusing to load seed knowledge in production; use the importer and the review workflow.")
    with SessionLocal() as session:
        summary = seed_knowledge(session)
        session.commit()
    print(f"Knowledge base loaded: {summary}.")
