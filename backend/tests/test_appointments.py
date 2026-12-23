import threading

from fastapi.testclient import TestClient

from app.main import app
from tests.conftest import register_patient


def _cardiologist_slot(client, name="Dr. Ananya Rao", kind="in_person"):
    docs = client.get("/api/v1/doctors", params={"specialty": "cardiology"}).json()["items"]
    doc = next(d for d in docs if d["full_name"] == name)
    slots = client.get(f"/api/v1/doctors/{doc['id']}/slots", params={"consultation_type": kind}).json()
    return doc, slots


def test_book_view_and_cancel(client, patient):
    doc, slots = _cardiologist_slot(client)
    r = client.post("/api/v1/appointments", headers=patient, json={"slot_id": slots[0]["id"], "reason": "Chest pain review"})
    assert r.status_code == 201
    appt = r.json()
    assert appt["status"] == "requested" and appt["doctor"]["name"] == "Dr. Ananya Rao"
    assert appt["patient_phone"] is None  # patient view does not echo provider-only fields

    # The slot is no longer offered.
    remaining = client.get(f"/api/v1/doctors/{doc['id']}/slots").json()
    assert slots[0]["id"] not in {s["id"] for s in remaining}

    assert [a["id"] for a in client.get("/api/v1/appointments/me", headers=patient).json()] == [appt["id"]]

    r = client.post(f"/api/v1/appointments/{appt['id']}/cancel", headers=patient, json={})
    assert r.status_code == 200 and r.json()["status"] == "cancelled"
    # Cancelling frees the slot for others, and the same slot can be booked again.
    assert slots[0]["id"] in {s["id"] for s in client.get(f"/api/v1/doctors/{doc['id']}/slots").json()}
    assert client.post("/api/v1/appointments", headers=patient, json={"slot_id": slots[0]["id"]}).status_code == 201


def test_double_booking_rejected(client, patient):
    _, slots = _cardiologist_slot(client)
    other = register_patient(client, "9700000001")
    assert client.post("/api/v1/appointments", headers=patient, json={"slot_id": slots[0]["id"]}).status_code == 201
    assert client.post("/api/v1/appointments", headers=other, json={"slot_id": slots[0]["id"]}).status_code == 409


def test_concurrent_requests_for_one_slot(client, session_factory):
    _, slots = _cardiologist_slot(client)
    headers = [register_patient(client, f"97000001{i:02d}") for i in range(6)]
    results: list[int] = []

    def book(h):
        with TestClient(app) as c:
            results.append(c.post("/api/v1/appointments", headers=h, json={"slot_id": slots[1]["id"]}).status_code)

    threads = [threading.Thread(target=book, args=(h,)) for h in headers]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(results) == [201] + [409] * 5


def test_idempotency_key(client, patient):
    _, slots = _cardiologist_slot(client)
    h = {**patient, "Idempotency-Key": "booking-abc"}
    first = client.post("/api/v1/appointments", headers=h, json={"slot_id": slots[0]["id"]})
    again = client.post("/api/v1/appointments", headers=h, json={"slot_id": slots[0]["id"]})
    assert first.status_code == 201 and again.status_code == 200
    assert first.json()["id"] == again.json()["id"]
    # Reusing the key for a different slot is an error, not a silent second booking.
    assert client.post("/api/v1/appointments", headers=h, json={"slot_id": slots[1]["id"]}).status_code == 422


def test_patients_cannot_see_each_others_appointments(client, patient):
    _, slots = _cardiologist_slot(client)
    appt = client.post("/api/v1/appointments", headers=patient, json={"slot_id": slots[0]["id"]}).json()
    stranger = register_patient(client, "9700000002")
    assert client.get(f"/api/v1/appointments/{appt['id']}", headers=stranger).status_code == 404
    assert client.post(f"/api/v1/appointments/{appt['id']}/cancel", headers=stranger, json={}).status_code == 404
    assert client.get("/api/v1/appointments/me", headers=stranger).json() == []


def test_provider_confirmation_and_permissions(client, patient, doctor, hospital_admin):
    _, slots = _cardiologist_slot(client)
    appt = client.post("/api/v1/appointments", headers=patient, json={"slot_id": slots[0]["id"]}).json()

    # Patients cannot confirm their own appointments.
    assert client.post(f"/api/v1/appointments/{appt['id']}/status", headers=patient,
                       json={"status": "confirmed"}).status_code == 404

    # A doctor of a different hospital cannot see it.
    other_doc = client.post("/api/v1/auth/login", json={"identifier": "9100000007", "password": "Doctor@123"}).json()
    oh = {"Authorization": f"Bearer {other_doc['access_token']}"}
    assert client.get(f"/api/v1/appointments/{appt['id']}", headers=oh).status_code == 404

    provider_list = client.get("/api/v1/appointments/provider", headers=doctor).json()
    assert provider_list[0]["patient_name"].startswith("Asha Patel")

    # Cannot complete an appointment that has not been confirmed.
    assert client.post(f"/api/v1/appointments/{appt['id']}/status", headers=doctor,
                       json={"status": "completed"}).status_code == 409
    r = client.post(f"/api/v1/appointments/{appt['id']}/status", headers=doctor, json={"status": "confirmed"})
    assert r.status_code == 200 and r.json()["status"] == "confirmed"
    # Cannot complete before the appointment time.
    assert client.post(f"/api/v1/appointments/{appt['id']}/status", headers=hospital_admin,
                       json={"status": "completed"}).status_code == 409
    # The Mumbai hospital admin can manage it (it is at their hospital).
    r = client.post(f"/api/v1/appointments/{appt['id']}/status", headers=hospital_admin,
                    json={"status": "cancelled", "note": "Doctor on leave"})
    assert r.status_code == 200 and r.json()["status"] == "cancelled"


def test_hospital_admin_limited_to_own_hospital(client, hospital_admin):
    patient = register_patient(client, "9700000003")
    _, slots = _cardiologist_slot(client, name="Dr. Arjun Malhotra")  # Delhi hospital
    appt = client.post("/api/v1/appointments", headers=patient, json={"slot_id": slots[0]["id"]}).json()
    assert client.get(f"/api/v1/appointments/{appt['id']}", headers=hospital_admin).status_code == 404
    assert client.post(f"/api/v1/appointments/{appt['id']}/status", headers=hospital_admin,
                       json={"status": "confirmed"}).status_code == 404


def test_reschedule(client, patient, doctor):
    _, slots = _cardiologist_slot(client)
    appt = client.post("/api/v1/appointments", headers=patient, json={"slot_id": slots[0]["id"]}).json()
    client.post(f"/api/v1/appointments/{appt['id']}/status", headers=doctor, json={"status": "confirmed"})
    r = client.post(f"/api/v1/appointments/{appt['id']}/reschedule", headers=patient, json={"slot_id": slots[2]["id"]})
    assert r.status_code == 200
    assert r.json()["status"] == "rescheduled" and r.json()["start_at"] == slots[2]["start_at"]
    # Old slot is free again.
    other = register_patient(client, "9700000004")
    assert client.post("/api/v1/appointments", headers=other, json={"slot_id": slots[0]["id"]}).status_code == 201


def test_doctor_creates_slots_without_overlap(client, doctor):
    body = {"start_at": "2099-03-01T04:30:00Z", "duration_minutes": 20, "count": 3}
    r = client.post("/api/v1/doctors/me/slots", headers=doctor, json=body)
    assert r.status_code == 201 and len(r.json()) == 3
    body["start_at"] = "2099-03-01T04:50:00Z"
    assert client.post("/api/v1/doctors/me/slots", headers=doctor, json=body).status_code == 409


def test_booking_limit(client):
    h = register_patient(client, "9700000005")
    _, slots = _cardiologist_slot(client)
    codes = [client.post("/api/v1/appointments", headers=h, json={"slot_id": s["id"]}).status_code for s in slots[:6]]
    assert codes == [201] * 5 + [429]
