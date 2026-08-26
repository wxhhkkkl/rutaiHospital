"""Contract tests: doctor workbench (US3)."""
import pytest

pytestmark = pytest.mark.contract


def test_overview_shape(client, admin, doctor_user, online_doctor, patient_id):
    # give the workbench doctor a pending consultation
    client.post(
        "/api/v1/consultations",
        headers=admin["headers"],
        json={"type": "text", "patient_id": patient_id, "doctor_id": doctor_user["doctor_id"]},
    )
    r = client.get("/api/v1/workbench/overview", headers=doctor_user["headers"])
    assert r.status_code == 200, r.text
    body = r.json()
    assert "today_schedule" in body
    assert "upcoming_schedule" in body
    assert len(body["pending_consultations"]) == 1
    assert body["pending_consultations"][0]["patient_name"] == "患者甲"
    assert body["total_unread"] >= 0


def test_overview_only_own_data(client, admin, doctor_user, online_doctor, patient_id):
    # another doctor's consultation must NOT appear in workbench doctor's overview
    other = client.post(
        "/api/v1/doctors",
        headers=admin["headers"],
        json={
            "name": "别科医生",
            "department_id": client.get("/api/v1/departments", headers=admin["headers"]).json()["items"][0]["id"],
            "can_online": True,
        },
    ).json()
    client.post(
        "/api/v1/consultations",
        headers=admin["headers"],
        json={"type": "text", "patient_id": patient_id, "doctor_id": other["id"]},
    )
    r = client.get("/api/v1/workbench/overview", headers=doctor_user["headers"])
    assert r.json()["pending_consultations"] == []


def test_workbench_requires_doctor_account(client, admin):
    r = client.get("/api/v1/workbench/overview", headers=admin["headers"])
    assert r.status_code == 403  # admin account not linked to a doctor record


def test_my_consultations_list(client, admin, doctor_user, patient_id):
    client.post(
        "/api/v1/consultations",
        headers=admin["headers"],
        json={"type": "text", "patient_id": patient_id, "doctor_id": doctor_user["doctor_id"]},
    )
    r = client.get("/api/v1/workbench/consultations", headers=doctor_user["headers"])
    assert r.status_code == 200
    assert r.json()["total"] == 1
    assert r.json()["items"][0]["doctor_id"] == doctor_user["doctor_id"]
