"""Contract tests: doctor endpoints (contracts/api.md §医生). T039."""
import pytest

pytestmark = pytest.mark.contract

DOCTOR_PAYLOAD = {"name": "张伟", "department": "内科", "title": "副主任医师", "license_no": "1101000001", "phone": "13800000000", "account_id": None}


def test_create_doctor(client, admin):
    r = client.post("/api/v1/doctors", headers=admin["headers"], json=DOCTOR_PAYLOAD)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["name"] == "张伟"
    assert body["status"] == "enabled"


def test_missing_required_fields(client, admin):
    r = client.post("/api/v1/doctors", headers=admin["headers"], json={"name": "张伟"})
    assert r.status_code == 422  # schema validation: department required (FR-007)
    r = client.post("/api/v1/doctors", headers=admin["headers"], json={"department": "内科"})
    assert r.status_code == 422


def test_duplicate_license_no(client, admin):
    assert client.post("/api/v1/doctors", headers=admin["headers"], json=DOCTOR_PAYLOAD).status_code == 201
    r = client.post("/api/v1/doctors", headers=admin["headers"], json={**DOCTOR_PAYLOAD, "name": "李四"})
    assert r.status_code == 409


def test_list_doctors_search(client, admin):
    client.post("/api/v1/doctors", headers=admin["headers"], json=DOCTOR_PAYLOAD)
    r = client.get("/api/v1/doctors", headers=admin["headers"], params={"keyword": "张伟"})
    assert r.status_code == 200
    assert r.json()["total"] == 1
    r = client.get("/api/v1/doctors", headers=admin["headers"], params={"keyword": "不存在"})
    assert r.json()["total"] == 0


def test_doctors_require_permission(client, masked_user):
    r = client.get("/api/v1/doctors", headers=masked_user["headers"])
    assert r.status_code == 403
