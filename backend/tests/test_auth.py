from tests.conftest import register_patient


def test_register_verify_and_me(client):
    r = client.post("/api/v1/auth/register", json={
        "full_name": "  Ravi   Kumar ", "phone": "+91 98765-43210", "email": "Ravi@Example.com",
        "password": "Secret123", "accept_terms": True, "preferred_language": "hi"})
    assert r.status_code == 201
    otp = r.json()["dev_otp"]

    # Cannot log in before the phone is verified.
    r = client.post("/api/v1/auth/login", json={"identifier": "9876543210", "password": "Secret123"})
    assert r.status_code == 403

    r = client.post("/api/v1/auth/verify-otp", json={"phone": "9876543210", "code": otp})
    assert r.status_code == 200
    user = r.json()["user"]
    assert user["phone"] == "+919876543210"
    assert user["full_name"] == "Ravi Kumar"
    assert user["email"] == "ravi@example.com"
    assert user["roles"] == ["patient"]

    # Email login works, case-insensitively.
    r = client.post("/api/v1/auth/login", json={"identifier": "RAVI@example.com", "password": "Secret123"})
    assert r.status_code == 200


def test_registration_requires_terms_and_strong_password(client):
    base = {"full_name": "A B", "phone": "9876500000", "password": "Secret123", "accept_terms": True}
    assert client.post("/api/v1/auth/register", json={**base, "accept_terms": False}).status_code == 400
    assert client.post("/api/v1/auth/register", json={**base, "password": "short"}).status_code == 422
    assert client.post("/api/v1/auth/register", json={**base, "phone": "12345"}).status_code == 422


def test_duplicate_verified_phone_rejected(client):
    r = client.post("/api/v1/auth/register", json={
        "full_name": "Copy", "phone": "9000000002", "password": "Secret123", "accept_terms": True})
    assert r.status_code == 409


def test_otp_locks_after_max_attempts(client):
    r = client.post("/api/v1/auth/register", json={
        "full_name": "Lock Test", "phone": "9811111111", "password": "Secret123", "accept_terms": True})
    real = r.json()["dev_otp"]
    wrong = "000000" if real != "000000" else "111111"
    for _ in range(5):
        assert client.post("/api/v1/auth/verify-otp", json={"phone": "9811111111", "code": wrong}).status_code == 400
    # Even the right code fails once the attempts are used up.
    assert client.post("/api/v1/auth/verify-otp", json={"phone": "9811111111", "code": real}).status_code == 400


def test_otp_send_rate_limit(client):
    client.post("/api/v1/auth/register", json={
        "full_name": "Rate Test", "phone": "9822222222", "password": "Secret123", "accept_terms": True})
    codes = [client.post("/api/v1/auth/request-otp", json={"phone": "9822222222"}).status_code for _ in range(5)]
    assert codes[-1] == 429


def test_request_otp_does_not_reveal_unknown_numbers(client):
    r = client.post("/api/v1/auth/request-otp", json={"phone": "9833333333"})
    assert r.status_code == 200 and r.json()["dev_otp"] is None


def test_wrong_password_and_logout_invalidates_token(client):
    assert client.post("/api/v1/auth/login", json={"identifier": "9000000002", "password": "nope1234"}).status_code == 401
    h = register_patient(client, "9844444444")
    assert client.get("/api/v1/auth/me", headers=h).status_code == 200
    assert client.post("/api/v1/auth/logout", headers=h).status_code == 204
    assert client.get("/api/v1/auth/me", headers=h).status_code == 401


def test_password_reset(client):
    register_patient(client, "9855555555")
    otp = client.post("/api/v1/auth/request-otp", json={"phone": "9855555555", "purpose": "reset_password"}).json()["dev_otp"]
    r = client.post("/api/v1/auth/reset-password", json={"phone": "9855555555", "code": otp, "new_password": "NewPass99"})
    assert r.status_code == 200
    assert client.post("/api/v1/auth/login", json={"identifier": "9855555555", "password": "NewPass99"}).status_code == 200


def test_profile_and_consent(client, patient):
    r = client.patch("/api/v1/patients/me", headers=patient, json={"city": "Pune", "state": "Maharashtra",
                                                                    "preferred_language": "hi"})
    assert r.status_code == 200
    assert r.json()["city"] == "Pune" and r.json()["user"]["preferred_language"] == "hi"
    r = client.post("/api/v1/patients/me/consents", headers=patient,
                    json={"purpose": "appointment_reminders", "status": "granted"})
    assert r.status_code == 201
    assert len(client.get("/api/v1/patients/me/consents", headers=patient).json()) == 2
