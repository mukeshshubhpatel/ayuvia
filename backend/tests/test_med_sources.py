"""Medication data sources: connectors, licence rules, review flow and what the public may see."""
import json

import httpx
import pytest
from sqlalchemy import select

from app.core.config import get_settings
from app.knowledge import enrich, india_import
from app.knowledge.sources.http import SourceClient
from app.knowledge.sources.names import ingredient_set, names_for
from app.knowledge.sources.registry import SOURCES
from app.knowledge.sources.us import Context, medlineplus, openfda_label, rxnorm
from app.main import app
from app.models.knowledge import Drug
from app.models.medsources import DrugCode, DrugSourceRecord, SourceSyncRun
from app.modules.admin.sources import get_source_client
from tests.conftest import login

API = "/api/v1"
LEAFLET_TEXT = "Acetaminophen is used to relieve mild to moderate pain"  # must never be stored


def _label(generic: str, brand: str, rx: bool = False, set_id: str = "set-1", warnings: str = "Liver warning.") -> dict:
    return {"set_id": set_id, "effective_time": "20250101", "version": "3", "warnings": [warnings],
            "indications_and_usage": ["Temporarily relieves minor aches and pains."],
            "openfda": {"generic_name": [generic], "brand_name": [brand], "manufacturer_name": ["Maker Inc"],
                        "product_type": ["HUMAN PRESCRIPTION DRUG" if rx else "HUMAN OTC DRUG"], "route": ["ORAL"],
                        "unii": ["362O9ITL9D"], "spl_set_id": [set_id]}}


class FakeSources:
    """Answers like the real APIs, for paracetamol (acetaminophen)."""

    def __init__(self) -> None:
        self.calls: list[str] = []
        self.label_warning = "Liver warning."

    def __call__(self, request: httpx.Request) -> httpx.Response:
        host, path, q = request.url.host, request.url.path, dict(request.url.params)
        self.calls.append(f"{host}{path}")
        if host == "rxnav.nlm.nih.gov":
            if path.endswith("/rxcui.json"):
                return httpx.Response(200, json={"idGroup": {"rxnormId": ["161"]}})
            if path.endswith("/properties.json"):
                return httpx.Response(200, json={"properties": {"rxcui": "161", "name": "acetaminophen", "tty": "IN"}})
            if path.endswith("/related.json"):
                return httpx.Response(200, json={"relatedGroup": {"conceptGroup": [{"tty": "SCD", "conceptProperties": [
                    {"rxcui": "198440", "name": "acetaminophen 500 MG Oral Tablet"},
                    {"rxcui": "857005", "name": "acetaminophen 325 MG / hydrocodone bitartrate 5 MG Oral Tablet"}]}]}})
        if host == "api.fda.gov":
            if path.endswith("/label.json"):
                return httpx.Response(200, json={"results": [
                    _label("ACETAMINOPHEN AND IBUPROFEN", "Combo"),  # different ingredients: ignored
                    _label("ACETAMINOPHEN", "Tylenol", rx=False, warnings=self.label_warning)]})
            if path.endswith("/drugsfda.json"):
                return httpx.Response(200, json={"meta": {"results": {"total": 2}}, "results": [{
                    "application_number": "NDA019872", "sponsor_name": "MAKER",
                    "submissions": [{"submission_type": "ORIG", "submission_status": "AP", "submission_status_date": "19950131"}],
                    "products": [{"brand_name": "TYLENOL", "dosage_form": "TABLET", "route": "ORAL",
                                  "marketing_status": "Over-the-counter",
                                  "active_ingredients": [{"name": "ACETAMINOPHEN", "strength": "500MG"}]}]}]})
            if path.endswith("/enforcement.json"):
                return httpx.Response(200, json={"results": [{"recall_number": "D-1-2025", "classification": "Class II",
                                                              "reason_for_recall": "Mislabeled", "report_date": "20250101",
                                                              "openfda": {"generic_name": ["ACETAMINOPHEN"]}}]})
            if path.endswith("/event.json"):
                assert "ACETAMINOPHEN" in q["search"]
                return httpx.Response(200, json={"results": [{"term": "OVERDOSE", "count": 900}, {"term": "NAUSEA", "count": 500}]})
        if host == "dailymed.nlm.nih.gov":
            return httpx.Response(200, json={"data": [
                {"setid": "set-1", "title": "TYLENOL (ACETAMINOPHEN) tablet [Maker]", "published_date": "Jan 01, 2025"},
                {"setid": "set-2", "title": "ACETAMINOPHEN AND CAFFEINE tablet [Other]", "published_date": "Jan 01, 2025"}]})
        if host == "connect.medlineplus.gov":
            assert q["mainSearchCriteria.v.c"] == "161"
            return httpx.Response(200, json={"feed": {"entry": [{
                "title": {"_value": "Acetaminophen"}, "link": [{"href": "https://medlineplus.gov/druginfo/meds/a681004.html"}],
                "summary": {"_value": LEAFLET_TEXT}}]}})
        if host == "pubchem.ncbi.nlm.nih.gov":
            return httpx.Response(200, json={"PropertyTable": {"Properties": [
                {"CID": 1983, "MolecularFormula": "C8H9NO2", "MolecularWeight": "151.16", "InChIKey": "RZVAJINKPMORJF-UHFFFAOYSA-N"}]}})
        return httpx.Response(404)


@pytest.fixture
def fake() -> FakeSources:
    return FakeSources()


@pytest.fixture
def source_client(fake) -> SourceClient:
    c = SourceClient(transport=httpx.MockTransport(fake), sleep=lambda s: None)
    yield c
    c.close()


def _paracetamol(db) -> Drug:
    return db.scalar(select(Drug).where(Drug.slug == "paracetamol"))


# ---------------------------------------------------------------- names and connectors

def test_ingredient_matching_ignores_salts_and_order():
    assert ingredient_set("AMOXICILLIN AND CLAVULANATE POTASSIUM") == names_for("amoxicillin-clavulanate").us_set
    assert ingredient_set("Metformin Hydrochloride") == names_for("metformin").us_set
    assert ingredient_set("ACETAMINOPHEN AND IBUPROFEN") != names_for("paracetamol").us_set
    assert names_for("paracetamol").us_ingredients == ("acetaminophen",)
    assert not names_for("domperidone").us_marketed
    from app.knowledge.sources.us import _title_ingredients
    assert _title_ingredients("TELMISARTAN TABLET [NUCARE]") == {"telmisartan"}
    assert _title_ingredients("GLUCOPHAGE (METFORMIN HYDROCHLORIDE) tablet [BMS]") == {"metformin"}


def test_connectors_keep_only_matching_products(source_client):
    n, ctx = names_for("paracetamol"), Context()
    rx = rxnorm(source_client, n, ctx)
    assert ctx.rxcui == "161" and rx.codes[0].code == "161"
    assert [d["rxcui"] for d in rx.records[0].data["clinical_drugs"]] == ["198440"]  # combination left out
    label = openfda_label(source_client, n, ctx).records[0]
    assert label.data["brand_name"] == ["Tylenol"] and label.data["labels_found"] == 1
    assert label.url.endswith("setid=set-1")


def test_medlineplus_stores_title_and_link_only(source_client):
    ctx = Context(rxcui="161")
    found = medlineplus(source_client, names_for("paracetamol"), ctx)
    assert [r.title for r in found.records] == ["Acetaminophen"]
    assert LEAFLET_TEXT not in json.dumps([r.data for r in found.records])


def test_licence_registry_covers_every_source():
    assert SOURCES["who_atc"].reuse == "licence" and SOURCES["cdsco"].reuse == "link"
    assert SOURCES["medlineplus"].reuse == "link" and SOURCES["dailymed"].reuse == "evidence"
    assert "does not endorse" in SOURCES["rxnorm"].attribution
    for s in SOURCES.values():
        assert s.terms_url.startswith("https://") and s.terms_checked_on


# ---------------------------------------------------------------- enrichment

def test_enrich_stores_unreviewed_and_is_idempotent(session_factory, source_client, fake):
    with session_factory() as db:
        outcomes = {o.source: o for o in enrich.enrich_drug(db, _paracetamol(db), enrich.FETCHABLE + ["cdsco", "who_atc"],
                                                            source_client)}
        assert outcomes["abdm_drug_registry"].outcome == "blocked" and "AC_ABDM_BASE_URL" in outcomes["abdm_drug_registry"].line()
        assert outcomes["cdsco"].outcome == "blocked" and outcomes["who_atc"].outcome == "blocked"
        assert outcomes["openfda"].created == 4  # label, approvals, recalls, adverse-event summary
        recs = db.scalars(select(DrugSourceRecord)).all()
        assert recs and {r.status for r in recs} == {"new"}
        assert {c.status for c in db.scalars(select(DrugCode))} == {"suggested"}
        assert LEAFLET_TEXT not in json.dumps([r.data for r in recs])
        assert db.scalar(select(SourceSyncRun).where(SourceSyncRun.source_key == "cdsco")).outcome == "blocked"
        # RxNorm runs before MedlinePlus, which needs the RxCUI.
        assert fake.calls.index("rxnav.nlm.nih.gov/REST/rxcui.json") < fake.calls.index("connect.medlineplus.gov/service")

        again = {o.source: o for o in enrich.enrich_drug(db, _paracetamol(db), ["openfda"], source_client)}
        assert again["openfda"].created == 0 and again["openfda"].unchanged == 4

        label = db.scalar(select(DrugSourceRecord).where(DrugSourceRecord.kind == "label"))
        label.status = "accepted"
        db.commit()
        fake.label_warning = "New boxed liver warning."
        changed = {o.source: o for o in enrich.enrich_drug(db, _paracetamol(db), ["openfda"], source_client)}
        assert changed["openfda"].changed == 1
        db.refresh(label)
        assert label.status == "new" and "Content changed" in label.review_note


def test_enrich_cli_reports_and_rejects_unknown_source(session_factory, source_client, capsys):
    assert enrich.main(["--drug", "paracetamol", "--sources", "rxnorm,nonsense"], session_factory, source_client) == 2
    assert enrich.main(["--drug", "paracetamol", "--sources", "rxnorm,pubchem"], session_factory, source_client) == 0
    out = capsys.readouterr().out
    assert "rxnorm: ok, 1 new" in out and "Nothing was published" in out


# ---------------------------------------------------------------- review and public view

def test_public_page_shows_only_reviewed_allowed_data(client, session_factory, source_client):
    with session_factory() as db:
        enrich.enrich_drug(db, _paracetamol(db), enrich.FETCHABLE, source_client)
    before = client.get(f"{API}/medicines/paracetamol").json()
    assert before["identifiers"] == [] and before["regulatory"] == [] and before["more_info"] == []
    assert before["atc_code"] is None  # WHO ATC needs a licence before it is shown

    reviewer = login(client, "9000000003", "Review@12345")
    patient = login(client, "9000000002", "Patient@123")
    assert client.get(f"{API}/admin/knowledge/sources/records", headers=patient).status_code == 403
    recs = client.get(f"{API}/admin/knowledge/sources/records?drug=paracetamol", headers=reviewer).json()
    by_kind = {r["kind"]: r for r in recs}
    assert by_kind["adverse_event_summary"]["reviewer_only"] and "not mean" in by_kind["adverse_event_summary"]["data"]["caveat"]

    url = f"{API}/admin/knowledge/sources/records"
    assert client.post(f"{url}/{by_kind['approval']['id']}", json={"action": "accept"}, headers=reviewer).status_code == 422
    for kind in ("approval", "label", "patient_info_link", "adverse_event_summary", "recall"):
        r = client.post(f"{url}/{by_kind[kind]['id']}", json={"action": "accept", "note": "Checked against the source page"},
                        headers=reviewer)
        assert r.status_code == 200 and r.json()["status"] == "accepted"
    codes = client.get(f"{API}/admin/knowledge/sources/codes?drug=paracetamol", headers=reviewer).json()
    rx = next(c for c in codes if c["system"] == "rxnorm")
    assert client.post(f"{API}/admin/knowledge/sources/codes/{rx['id']}", json={"action": "verify"}, headers=reviewer).json()["status"] == "verified"

    d = client.get(f"{API}/medicines/paracetamol").json()
    assert [(i["system"], i["code"]) for i in d["identifiers"]] == [("rxnorm", "161")]
    assert len(d["regulatory"]) == 1 and d["regulatory"][0]["jurisdiction"] == "US"
    assert "not mean the medicine is approved in India" in d["regulatory"][0]["summary"]
    assert {m["kind"] for m in d["more_info"]} == {"label", "patient_leaflet"}
    page = json.dumps(d)
    assert "OVERDOSE" not in page and "Mislabeled" not in page and "Liver warning" not in page
    assert {a["source"] for a in d["attributions"]} >= {"openFDA", "RxNorm (RxNav API)", "MedlinePlus Connect"}
    hi = client.get(f"{API}/medicines/paracetamol?lang=hi").json()
    assert "भारत" in hi["regulatory"][0]["summary"]


def test_reviewer_can_fetch_from_admin(client, fake):
    app.dependency_overrides[get_source_client] = lambda: SourceClient(transport=httpx.MockTransport(fake), sleep=lambda s: None)
    reviewer = login(client, "9000000003", "Review@12345")
    r = client.post(f"{API}/admin/knowledge/sources/fetch/paracetamol", json={"sources": ["rxnorm"]}, headers=reviewer)
    assert r.status_code == 200 and r.json()["results"][0]["created"] == 1
    assert client.post(f"{API}/admin/knowledge/sources/fetch/paracetamol", json={"sources": ["bogus"]},
                       headers=reviewer).status_code == 422
    sources = {s["key"]: s for s in client.get(f"{API}/admin/knowledge/sources", headers=reviewer).json()}
    assert sources["rxnorm"]["records"] == 1 and sources["rxnorm"]["last_fetched"]
    assert not sources["who_atc"]["licence_held"] and sources["cdsco"]["blocked_reason"]


# ---------------------------------------------------------------- India imports

def test_cdsco_approvals_csv_uses_reviewer_wording(client, session_factory, tmp_path):
    f = tmp_path / "approvals.csv"
    f.write_text("drug,kind,title,url,summary_en,summary_hi,document_date\n"
                 "paracetamol,approval,CDSCO list of approved drugs,https://cdsco.gov.in/opencms/example.pdf,"
                 "Approved for sale in India; sold under many brands.,भारत में बिक्री के लिए स्वीकृत।,2025-03-04\n",
                 encoding="utf-8")
    assert india_import.main(["approvals", str(f)], session_factory) == 0
    bad = tmp_path / "bad.csv"
    bad.write_text("drug,kind,title,url,summary_en\nparacetamol,approval,X,http://x,short\n", encoding="utf-8")
    assert india_import.main(["approvals", str(bad)], session_factory) == 2

    reviewer = login(client, "9000000003", "Review@12345")
    rec = client.get(f"{API}/admin/knowledge/sources/records?source=cdsco", headers=reviewer).json()[0]
    client.post(f"{API}/admin/knowledge/sources/records/{rec['id']}",
                json={"action": "accept", "note": "Matches the CDSCO list, page 4"}, headers=reviewer)
    d = client.get(f"{API}/medicines/paracetamol").json()
    assert d["regulatory"][0] == {"jurisdiction": "IN", "authority": "Central Drugs Standard Control Organisation",
                                  "summary": "Approved for sale in India; sold under many brands.",
                                  "url": "https://cdsco.gov.in/opencms/example.pdf", "checked_on": d["regulatory"][0]["checked_on"]}


def test_abdm_export_makes_unverified_brands_and_drops_unlicensed_snomed(session_factory, tmp_path, capsys):
    assert not get_settings().snomed_licensed
    f = tmp_path / "abdm.csv"
    f.write_text("brand_name,manufacturer,dosage_form,strength,ingredients,abdm_code,snomed_code,source_url\n"
                 "Testamol,Test Pharma,tablet,650 mg,paracetamol:650 mg,ABDM-123,123456789,\n"
                 ",,,,paracetamol,ABDM-G1,987654321,\n", encoding="utf-8")
    assert india_import.main(["abdm", str(f)], session_factory) == 0
    assert "SNOMED CT codes dropped" in capsys.readouterr().out
    with session_factory() as db:
        codes = {(c.system, c.code, c.status) for c in db.scalars(select(DrugCode))}
        assert codes == {("abdm", "ABDM-G1", "suggested")}
        rec = db.scalar(select(DrugSourceRecord).where(DrugSourceRecord.source_key == "abdm_drug_registry"))
        assert rec.status == "new" and "snomed_code" not in rec.data
        from app.models.knowledge import DrugBrand
        b = db.scalar(select(DrugBrand).where(DrugBrand.brand_name == "Testamol"))
        assert b.status == "unverified"
