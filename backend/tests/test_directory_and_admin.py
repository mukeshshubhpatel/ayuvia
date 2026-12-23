from app.models.audit import AuditLog, verify_audit_chain
from tests.conftest import register_patient


def test_doctor_search_filters(client):
    r = client.get("/api/v1/doctors", params={"specialty": "cardiology"})
    assert r.status_code == 200
    assert {d["full_name"] for d in r.json()["items"]} == {"Dr. Ananya Rao", "Dr. Arjun Malhotra"}
    r = client.get("/api/v1/doctors", params={"city": "lucknow", "language": "ur"})
    assert [d["full_name"] for d in r.json()["items"]] == ["Dr. Imran Ansari"]
    r = client.get("/api/v1/doctors", params={"consultation_type": "online", "specialty": "cardiology"})
    assert [d["full_name"] for d in r.json()["items"]] == ["Dr. Ananya Rao"]
    r = client.get("/api/v1/doctors", params={"q": "nair"})
    assert r.json()["items"][0]["next_available_at"] is not None


def test_pending_doctor_hidden_until_verified(client, admin):
    names = {d["full_name"] for d in client.get("/api/v1/doctors", params={"page_size": 50}).json()["items"]}
    assert "Dr. Pending Applicant (demo)" not in names

    queue = client.get("/api/v1/admin/doctors", headers=admin).json()["items"]
    pending = next(d for d in queue if d["registration_number"] == "DEMO-MH-99999")
    assert client.get(f"/api/v1/doctors/{pending['id']}").status_code == 404

    # A registration number on file is not proof: verifying needs recorded evidence.
    r = client.post(f"/api/v1/admin/doctors/{pending['id']}/verification", headers=admin, json={"decision": "verified"})
    assert r.status_code == 400
    r = client.post(f"/api/v1/admin/doctors/{pending['id']}/verification", headers=admin,
                    json={"decision": "verified", "evidence": "Council register lookup (demo)"})
    assert r.status_code == 200 and r.json()["verification_status"] == "verified"
    assert client.get(f"/api/v1/doctors/{pending['id']}").status_code == 200


def test_doctor_application_flow(client):
    h = register_patient(client, "9866666666", "Dr. New Applicant")
    spec = client.get("/api/v1/specialties").json()[0]["id"]
    body = {"registration_number": "abc-123", "registration_council": "Kerala Medical Council",
            "qualification": "MBBS", "specialty_ids": [spec], "languages": ["EN", "ml"]}
    r = client.post("/api/v1/doctors/apply", headers=h, json=body)
    assert r.status_code == 201
    assert r.json()["verification_status"] == "pending" and r.json()["registration_number"] == "ABC-123"
    # Same council + number from another account is caught.
    h2 = register_patient(client, "9877777777")
    assert client.post("/api/v1/doctors/apply", headers=h2, json=body).status_code == 409
    # Unverified doctors cannot publish slots.
    r = client.post("/api/v1/doctors/me/slots", headers=h, json={"start_at": "2099-01-01T05:00:00Z"})
    assert r.status_code == 403


def test_hospital_search_and_detail(client):
    r = client.get("/api/v1/hospitals", params={"emergency": True})
    assert r.json()["total"] == 3
    r = client.get("/api/v1/hospitals", params={"specialty": "pediatrics", "city": "Bengaluru"})
    [h] = r.json()["items"]
    detail = client.get(f"/api/v1/hospitals/{h['id']}").json()
    assert len(detail["doctors"]) == 3
    assert "pending" not in {x["name"] for x in client.get("/api/v1/hospitals", params={"page_size": 50}).json()["items"]}


def test_admin_endpoints_require_admin(client, patient, doctor):
    assert client.get("/api/v1/admin/dashboard").status_code == 401
    assert client.get("/api/v1/admin/dashboard", headers=patient).status_code == 403
    assert client.get("/api/v1/admin/dashboard", headers=doctor).status_code == 403
    assert client.get("/api/v1/admin/audit-logs", headers=patient).status_code == 403


def test_suspension_signs_user_out(client, admin):
    h = register_patient(client, "9888888888")
    me = client.get("/api/v1/auth/me", headers=h).json()
    r = client.post(f"/api/v1/admin/users/{me['id']}/status", headers=admin,
                    json={"status": "suspended", "reason": "test"})
    assert r.status_code == 200 and r.json()["phone_masked"].count("*") == 5
    assert client.get("/api/v1/auth/me", headers=h).status_code == 401
    assert client.post("/api/v1/auth/login", json={"identifier": "9888888888", "password": "Secret123"}).status_code == 403


def test_articles_published_only_and_review_rules(client, admin):
    r = client.get("/api/v1/articles", params={"lang": "en"})
    slugs = {a["slug"] for a in r.json()["items"]}
    assert "dengue" in slugs and "asthma-basics" not in slugs
    assert client.get("/api/v1/articles/asthma-basics").status_code == 404

    art = client.get("/api/v1/articles/type-2-diabetes", params={"lang": "hi"}).json()
    assert art["language"] == "hi" and art["sources"] and art["available_languages"] == ["en", "hi"]

    reviewer = client.post("/api/v1/auth/login", json={"identifier": "9000000003", "password": "Review@12345"}).json()
    rh = {"Authorization": f"Bearer {reviewer['access_token']}"}
    [draft] = client.get("/api/v1/admin/articles", headers=rh).json()
    assert "warning_signs" in draft["missing_sections"]
    r = client.post(f"/api/v1/admin/articles/{draft['id']}/review", headers=rh, json={"decision": "publish"})
    assert r.status_code == 400


def test_audit_chain_detects_tampering(client, admin, session_factory):
    assert client.get("/api/v1/admin/audit-logs/verify", headers=admin).json()["intact"] is True
    with session_factory() as db:
        row = db.query(AuditLog).order_by(AuditLog.seq).first()
        row.action = "something.else"
        db.commit()
        intact, bad = verify_audit_chain(db)
    assert intact is False and bad == row.seq
