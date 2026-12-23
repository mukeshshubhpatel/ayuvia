"""Knowledge base integrity, condition library, medicines, interactions, imports and review."""
import json
from pathlib import Path

from sqlalchemy import select

from app.knowledge import importer
from app.knowledge.data.medicines import BRANDS, DRUGS, INTERACTIONS
from app.knowledge.data.symptoms import SYMPTOMS
from app.knowledge.loader import condition_problems, drug_problems
from app.knowledge.seed import CONDITIONS
from app.models.directory import Specialty
from app.models.knowledge import Condition, Drug
from tests.conftest import login

EXAMPLE = Path(__file__).parents[1] / "app" / "knowledge" / "examples" / "conditions_example.json"
API = "/api/v1"


# ---------------------------------------------------------------- seed data integrity

def test_seed_data_is_consistent(session_factory):
    codes = {s.code for s in SYMPTOMS}
    assert len(codes) == len(SYMPTOMS), "duplicate symptom codes"
    for c in CONDITIONS:
        assert {l.code for l in c.symptoms} <= codes, c.slug
        assert c.references, f"{c.slug} has no references"
        en = c.content["en"]
        for field in ("description", "symptoms", "causes", "risk_factors", "diagnosis", "treatment", "prevention",
                      "emergency_signs"):
            assert getattr(en, field), f"{c.slug}: empty {field}"
        assert "hi" in c.content and c.content["hi"].emergency_signs, f"{c.slug}: Hindi emergency signs missing"
    slugs = {d.slug for d in DRUGS}
    assert all(slug in slugs for b in BRANDS for slug, _ in b.ingredients)
    assert all(set(i.drugs) <= slugs for i in INTERACTIONS)
    with session_factory() as db:
        specialties = set(db.scalars(select(Specialty.slug)))
        assert {c.specialty for c in CONDITIONS} <= specialties
        for c in db.scalars(select(Condition)).unique():
            assert c.review_status == "published" and condition_problems(c) == [], c.slug
            assert c.next_review_due is not None
        for d in db.scalars(select(Drug)).unique():
            assert drug_problems(d) == [], d.slug


def test_disease_record_has_requested_fields(client):
    """The standard disease format: ID, names, description, symptoms, causes, risk factors, diagnosis,
    treatment, prevention, emergency care, references, reviewer, review date."""
    d = client.get(f"{API}/conditions/dengue").json()
    assert d["slug"] == "dengue" and d["icd10_code"] == "A90"
    assert d["name"] == "Dengue" and "Breakbone fever" in d["alternative_names"] and d["summary"]
    for section in ("symptoms", "causes", "risk_factors", "diagnosis", "treatment", "prevention", "emergency_signs"):
        assert d["sections"][section], section
    assert d["references"] and d["references"][0]["url"].startswith("https://")
    assert d["reviewer_name"] and d["reviewed_at"] and d["next_review_due"]
    assert d["specialty"]["slug"] == "general-medicine"


# ---------------------------------------------------------------- condition library

def test_condition_search_in_any_language(client):
    for q, slug in (("peeliya", "viral-hepatitis"), ("मधुमेह", "type-2-diabetes"), ("lakwa", "stroke"), ("I21", "heart-attack")):
        items = client.get(f"{API}/conditions", params={"q": q}).json()["items"]
        assert slug in [i["slug"] for i in items], q
    letter = client.get(f"{API}/conditions", params={"letter": "d"}).json()["items"]
    assert [i["slug"] for i in letter] == ["dengue", "depression"]
    systems = {b["name"]: b["count"] for b in client.get(f"{API}/conditions/body-systems").json()}
    assert sum(systems.values()) == len(CONDITIONS)


def test_hindi_detail_falls_back_to_english_per_field(client):
    d = client.get(f"{API}/conditions/dengue", params={"lang": "hi"}).json()
    assert d["name"] == "डेंगू" and d["language"] == "hi"
    assert d["sections"]["emergency_signs"][0].startswith("पेट")           # translated
    assert "causes" in d["fallback_fields"] and d["sections"]["causes"]     # English fallback, flagged


def test_unpublished_condition_is_hidden(client, session_factory):
    with session_factory() as db:
        c = db.scalar(select(Condition).where(Condition.slug == "scabies"))
        c.review_status = "draft"
        db.commit()
    assert client.get(f"{API}/conditions/scabies").status_code == 404
    assert "scabies" not in [i["slug"] for i in client.get(f"{API}/conditions", params={"q": "scabies"}).json()["items"]]


# ---------------------------------------------------------------- medicines and interactions

def test_medicine_search_by_brand_and_detail(client):
    items = client.get(f"{API}/medicines", params={"q": "dolo"}).json()["items"]
    assert [i["slug"] for i in items] == ["paracetamol"]
    d = client.get(f"{API}/medicines/warfarin").json()
    assert d["rx_required"] and d["sections"]["precautions"] and d["references"]
    assert d["interactions"][0]["severity"] == "major"
    assert all(b["status"] == "unverified" for b in d["brands"])  # brands need checking before they are shown as verified


def test_interaction_checker_expands_brands_and_finds_duplicates(client):
    assert client.get(f"{API}/medicines/lookup", params={"q": "o"}).status_code == 422  # at least 2 characters
    combiflam = client.get(f"{API}/medicines/lookup", params={"q": "combiflam"}).json()[0]
    dolo = client.get(f"{API}/medicines/lookup", params={"q": "dolo"}).json()[0]
    r = client.post(f"{API}/medicines/interactions", json={"items": [
        {"kind": "brand", "id": dolo["id"]}, {"kind": "brand", "id": combiflam["id"]}, {"kind": "drug", "id": "warfarin"}]})
    assert r.status_code == 200, r.text
    body = r.json()
    assert [(i["severity"], {d["slug"] for d in i["drugs"]}) for i in body["interactions"]][0] == ("major", {"ibuprofen", "warfarin"})
    assert body["duplicates"][0]["drug"]["slug"] == "paracetamol" and len(body["duplicates"][0]["items"]) == 2
    assert body["pairs_checked"] == 3 and body["disclaimer"]


def test_interaction_checker_validation(client):
    assert client.post(f"{API}/medicines/interactions", json={"items": [{"kind": "drug", "id": "warfarin"}]}).status_code == 422
    r = client.post(f"{API}/medicines/interactions", json={"items": [{"kind": "drug", "id": "warfarin"}, {"kind": "drug", "id": "nope"}]})
    assert r.status_code == 404
    r = client.post(f"{API}/medicines/interactions", json={"items": [{"kind": "drug", "id": "amlodipine"}, {"kind": "drug", "id": "metformin"}]})
    assert r.json()["interactions"] == []  # no known interaction: says nothing rather than inventing one


def test_interaction_language(client):
    r = client.post(f"{API}/medicines/interactions", json={"lang": "hi", "items": [
        {"kind": "drug", "id": "levothyroxine"}, {"kind": "drug", "id": "ferrous-sulfate"}]}).json()
    assert r["interactions"][0]["effect"].startswith("आयरन")


# ---------------------------------------------------------------- import and review workflow

def test_import_creates_hidden_draft_then_reviewer_publishes(client, session_factory, capsys):
    assert importer.main(["conditions", str(EXAMPLE), "--dry-run"], session_factory) == 0
    assert "Dry run" in capsys.readouterr().out
    assert client.get(f"{API}/conditions/measles").status_code == 404

    assert importer.main(["conditions", str(EXAMPLE)], session_factory) == 0
    assert client.get(f"{API}/conditions/measles").status_code == 404  # drafts are never public

    reviewer = login(client, "9000000003", "Review@12345")
    patient = login(client, "9000000002", "Patient@123")
    queue = client.get(f"{API}/admin/knowledge/queue", headers=reviewer).json()
    assert {"kind": "condition", "slug": "measles"}.items() <= next(q for q in queue if q["slug"] == "measles").items()
    assert client.post(f"{API}/admin/knowledge/conditions/measles", json={"action": "publish"}, headers=patient).status_code == 403
    r = client.post(f"{API}/admin/knowledge/conditions/measles", json={"action": "publish", "note": "Checked against WHO"},
                    headers=reviewer)
    assert r.status_code == 200 and r.json()["status"] == "published"
    d = client.get(f"{API}/conditions/measles").json()
    assert d["reviewer_name"].startswith("Demo Medical Reviewer") and d["next_review_due"]


def test_import_rejects_bad_files_and_protects_published(client, session_factory, tmp_path, capsys):
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps([{"slug": "Bad Slug", "body_system": "x", "content": {}}]), encoding="utf-8")
    assert importer.main(["conditions", str(bad)], session_factory) == 2
    assert "problem" in capsys.readouterr().err

    unknown = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    unknown[0]["symptoms"].append({"code": "made_up_symptom", "weight": 0.5})
    f = tmp_path / "unknown.json"
    f.write_text(json.dumps(unknown), encoding="utf-8")
    assert importer.main(["conditions", str(f)], session_factory) == 2
    assert "nothing saved" in capsys.readouterr().err

    # Re-importing over a published record skips it unless --replace-published, which sends it back to review.
    dengue = [{"slug": "dengue", "body_system": "Infections", "content": {"en": {"name": "Dengue (edited)"}}}]
    f2 = tmp_path / "dengue.json"
    f2.write_text(json.dumps(dengue), encoding="utf-8")
    assert importer.main(["conditions", str(f2)], session_factory) == 0
    assert "skipped" in capsys.readouterr().out
    assert client.get(f"{API}/conditions/dengue").json()["name"] == "Dengue"
    assert importer.main(["conditions", str(f2), "--replace-published"], session_factory) == 0
    assert client.get(f"{API}/conditions/dengue").status_code == 404
    # ...and that incomplete record cannot be published.
    reviewer = login(client, "9000000003", "Review@12345")
    r = client.post(f"{API}/admin/knowledge/conditions/dengue", json={"action": "publish"}, headers=reviewer)
    assert r.status_code == 422 and "no references" in r.json()["detail"]["problems"]


def test_brand_verification_needs_evidence(client):
    reviewer = login(client, "9000000003", "Review@12345")
    brands = client.get(f"{API}/admin/knowledge/brands", headers=reviewer).json()
    dolo = next(b for b in brands if b["brand_name"] == "Dolo 650")
    url = f"{API}/admin/knowledge/brands/{dolo['id']}"
    assert client.post(url, json={"status": "verified", "evidence": ""}, headers=reviewer).status_code == 422
    assert client.post(url, json={"status": "verified", "evidence": "Pack label photo and CDSCO list, 2026-12-22"},
                       headers=reviewer).json()["status"] == "verified"
    detail = client.get(f"{API}/medicines/paracetamol").json()
    assert next(b for b in detail["brands"] if b["brand_name"] == "Dolo 650")["status"] == "verified"
    summary = client.get(f"{API}/admin/knowledge/summary", headers=reviewer).json()
    assert summary["brands_by_status"]["verified"] == 1 and summary["conditions_by_status"]["published"] == len(CONDITIONS)
