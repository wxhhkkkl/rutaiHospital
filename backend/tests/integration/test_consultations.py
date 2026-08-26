"""Integration tests: consultation processing flow (US2)."""
import pytest

pytestmark = pytest.mark.integration


def test_text_consultation_full_flow(client, admin, online_doctor, patient_id):
    cid = client.post(
        "/api/v1/consultations",
        headers=admin["headers"],
        json={"type": "text", "patient_id": patient_id, "doctor_id": online_doctor["id"]},
    ).json()["id"]

    # patient messages, doctor replies
    client.post(
        f"/api/v1/consultations/{cid}/messages",
        headers=admin["headers"],
        json={"sender": "patient", "content_type": "text", "content": "最近总是头痛"},
    )
    client.post(
        f"/api/v1/consultations/{cid}/messages",
        headers=admin["headers"],
        json={"sender": "doctor", "content_type": "text", "content": "多久了？"},
    )

    # mark patient message as read
    r = client.post(f"/api/v1/consultations/{cid}/read", headers=admin["headers"])
    assert r.json()["marked"] == 1

    # finish
    client.patch(f"/api/v1/consultations/{cid}/status", headers=admin["headers"], json={"status": "ongoing"})
    r = client.patch(f"/api/v1/consultations/{cid}/status", headers=admin["headers"], json={"status": "finished"})
    assert r.status_code == 200
    assert r.json()["status"] == "finished"
    assert r.json()["ended_at"] is not None

    # detail shows full ordered history
    detail = client.get(f"/api/v1/consultations/{cid}", headers=admin["headers"]).json()
    assert len(detail["messages"]) == 2
    assert [m["sender"] for m in detail["messages"]] == ["patient", "doctor"]


def test_phone_appointment_flow(client, admin, online_doctor, patient_id):
    cid = client.post(
        "/api/v1/consultations",
        headers=admin["headers"],
        json={
            "type": "phone", "patient_id": patient_id, "doctor_id": online_doctor["id"],
            "appointment_at": "2026-09-09T09:00:00",
        },
    ).json()["id"]
    # conflict with overlapping appointment
    r = client.post(
        "/api/v1/consultations",
        headers=admin["headers"],
        json={
            "type": "phone", "patient_id": patient_id, "doctor_id": online_doctor["id"],
            "appointment_at": "2026-09-09T09:15:00",
        },
    )
    assert r.status_code == 409

    # doctor can start and finish the appointment consult
    client.patch(f"/api/v1/consultations/{cid}/status", headers=admin["headers"], json={"status": "ongoing"})
    r = client.patch(f"/api/v1/consultations/{cid}/status", headers=admin["headers"], json={"status": "finished"})
    assert r.status_code == 200
