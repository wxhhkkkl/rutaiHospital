"""Contract tests: consultations (US2)."""
import pytest

pytestmark = pytest.mark.contract


def _create(client, admin, online_doctor, patient_id, **overrides):
    body = {"type": "text", "patient_id": patient_id, "doctor_id": online_doctor["id"]}
    body.update(overrides)
    return client.post("/api/v1/consultations", headers=admin["headers"], json=body)


def test_create_text_consultation(client, admin, online_doctor, patient_id):
    r = _create(client, admin, online_doctor, patient_id)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["type"] == "text"
    assert body["status"] == "pending"
    assert body["doctor_name"] == "值班医生"


def test_create_phone_consultation(client, admin, online_doctor, patient_id):
    r = _create(client, admin, online_doctor, patient_id, type="phone", appointment_at="2026-09-08T09:30:00")
    assert r.status_code == 201, r.text
    assert r.json()["appointment_at"] is not None


def test_phone_requires_appointment(client, admin, online_doctor, patient_id):
    r = _create(client, admin, online_doctor, patient_id, type="phone")
    assert r.status_code == 422


def test_phone_time_conflict(client, admin, online_doctor, patient_id):
    assert _create(
        client, admin, online_doctor, patient_id, type="phone", appointment_at="2026-09-08T09:30:00"
    ).status_code == 201
    # overlapping slot within the 30-min window
    r = _create(client, admin, online_doctor, patient_id, type="phone", appointment_at="2026-09-08T09:40:00")
    assert r.status_code == 409
    # non-overlapping slot on the same day is fine
    r = _create(client, admin, online_doctor, patient_id, type="phone", appointment_at="2026-09-08T14:00:00")
    assert r.status_code == 201


def test_non_online_doctor_rejected(client, admin, patient_id):
    dept = client.post("/api/v1/departments", headers=admin["headers"], json={"name": "普通科"}).json()
    offline = client.post(
        "/api/v1/doctors",
        headers=admin["headers"],
        json={"name": "普通医生", "department_id": dept["id"], "can_online": False},
    ).json()
    r = _create(client, admin, {"id": offline["id"]}, patient_id)
    assert r.status_code == 422


def test_send_and_read_message(client, admin, online_doctor, patient_id):
    cid = _create(client, admin, online_doctor, patient_id).json()["id"]
    r = client.post(
        f"/api/v1/consultations/{cid}/messages",
        headers=admin["headers"],
        json={"sender": "patient", "content_type": "text", "content": "医生您好"},
    )
    assert r.status_code == 200, r.text
    assert r.json()["messages"][0]["content"] == "医生您好"
    assert r.json()["messages"][0]["is_read"] is False

    r = client.post(f"/api/v1/consultations/{cid}/read", headers=admin["headers"])
    assert r.status_code == 200
    assert r.json()["marked"] == 1

    detail = client.get(f"/api/v1/consultations/{cid}", headers=admin["headers"]).json()
    assert detail["messages"][0]["is_read"] is True


def test_status_flow(client, admin, online_doctor, patient_id):
    cid = _create(client, admin, online_doctor, patient_id).json()["id"]
    assert client.patch(f"/api/v1/consultations/{cid}/status", headers=admin["headers"], json={"status": "ongoing"}).status_code == 200
    assert client.patch(f"/api/v1/consultations/{cid}/status", headers=admin["headers"], json={"status": "finished"}).status_code == 200
    # illegal transition finished -> pending
    r = client.patch(f"/api/v1/consultations/{cid}/status", headers=admin["headers"], json={"status": "pending"})
    assert r.status_code == 409


def test_list_consultations_filter(client, admin, online_doctor, patient_id):
    _create(client, admin, online_doctor, patient_id)
    _create(client, admin, online_doctor, patient_id, type="phone", appointment_at="2026-09-08T10:00:00")
    r = client.get("/api/v1/consultations", headers=admin["headers"], params={"type": "phone"})
    assert r.status_code == 200
    assert r.json()["total"] == 1
    assert r.json()["items"][0]["type"] == "phone"


def test_consultations_require_permission(client, masked_user):
    r = client.get("/api/v1/consultations", headers=masked_user["headers"])
    assert r.status_code == 403
