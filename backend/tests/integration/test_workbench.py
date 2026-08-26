"""Integration tests: workbench aggregation (US3)."""
import pytest

pytestmark = pytest.mark.integration


def test_workbench_shows_schedule_and_tasks(client, admin, doctor_user, online_doctor, patient_id):
    # create a schedule for the workbench doctor
    client.post(
        "/api/v1/schedule-templates",
        headers=admin["headers"],
        json={
            "name": "工作台模板",
            "days": [{"weekday": 1, "start_time": "08:00", "end_time": "12:00",
                      "doctor_ids": [doctor_user["doctor_id"]]}],
        },
    )
    # create a pending consultation with a patient message
    cid = client.post(
        "/api/v1/consultations",
        headers=admin["headers"],
        json={"type": "text", "patient_id": patient_id, "doctor_id": doctor_user["doctor_id"]},
    ).json()["id"]
    client.post(
        f"/api/v1/consultations/{cid}/messages",
        headers=admin["headers"],
        json={"sender": "patient", "content_type": "text", "content": "你好"},
    )

    overview = client.get("/api/v1/workbench/overview", headers=doctor_user["headers"]).json()
    assert len(overview["pending_consultations"]) == 1
    assert overview["pending_consultations"][0]["unread_count"] == 1
    assert overview["total_unread"] == 1

    # after the doctor reads, unread drops
    client.post(f"/api/v1/consultations/{cid}/read", headers=doctor_user["headers"])
    overview = client.get("/api/v1/workbench/overview", headers=doctor_user["headers"]).json()
    assert overview["total_unread"] == 0


def test_doctor_can_work_own_consultation(client, admin, doctor_user, patient_id):
    cid = client.post(
        "/api/v1/consultations",
        headers=admin["headers"],
        json={"type": "text", "patient_id": patient_id, "doctor_id": doctor_user["doctor_id"]},
    ).json()["id"]
    # doctor (without consultation.view) can access own consultation detail
    r = client.get(f"/api/v1/consultations/{cid}", headers=doctor_user["headers"])
    assert r.status_code == 200
    # doctor can send a message on own consultation
    r = client.post(
        f"/api/v1/consultations/{cid}/messages",
        headers=doctor_user["headers"],
        json={"sender": "doctor", "content_type": "text", "content": "收到"},
    )
    assert r.status_code == 200
    # doctor can finish own consultation
    client.patch(f"/api/v1/consultations/{cid}/status", headers=doctor_user["headers"], json={"status": "ongoing"})
    r = client.patch(f"/api/v1/consultations/{cid}/status", headers=doctor_user["headers"], json={"status": "finished"})
    assert r.status_code == 200
