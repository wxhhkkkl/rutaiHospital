"""Contract tests: doctor endpoints (医生管理). Doctor belongs to a department."""
import pytest

pytestmark = pytest.mark.contract


def _make_dept(client, admin, name="内科"):
    r = client.post("/api/v1/departments", headers=admin["headers"], json={"name": name})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _payload(client, admin, **overrides):
    base = {
        "name": "张伟", "department_id": _make_dept(client, admin),
        "title": "副主任医师", "license_no": "1101000001", "phone": "13800000000",
        "account_id": None, "his_id": "HIS-DOC-0001",
    }
    base.update(overrides)
    return base


def test_create_doctor(client, admin):
    r = client.post("/api/v1/doctors", headers=admin["headers"], json=_payload(client, admin))
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["name"] == "张伟"
    assert body["department_id"] > 0
    assert body["department_name"] == "内科"
    assert body["his_id"] == "HIS-DOC-0001"
    assert body["status"] == "enabled"


def test_missing_required_fields(client, admin):
    r = client.post("/api/v1/doctors", headers=admin["headers"], json={"name": "张伟"})
    assert r.status_code == 422  # department_id required
    r = client.post("/api/v1/doctors", headers=admin["headers"], json={"department_id": 1})
    assert r.status_code == 422  # name required


def test_nonexistent_department_rejected(client, admin):
    r = client.post(
        "/api/v1/doctors",
        headers=admin["headers"],
        json={"name": "张伟", "department_id": 99999},
    )
    assert r.status_code == 422  # 科室不存在


def test_duplicate_license_no(client, admin):
    payload = _payload(client, admin)
    assert client.post("/api/v1/doctors", headers=admin["headers"], json=payload).status_code == 201
    r = client.post("/api/v1/doctors", headers=admin["headers"], json={**payload, "name": "李四"})
    assert r.status_code == 409


def test_duplicate_his_id(client, admin):
    payload = _payload(client, admin)
    assert client.post("/api/v1/doctors", headers=admin["headers"], json=payload).status_code == 201
    r = client.post(
        "/api/v1/doctors",
        headers=admin["headers"],
        json={**payload, "name": "李四", "license_no": "1101000002"},
    )
    assert r.status_code == 409  # his_id duplicate


def test_list_doctors_search(client, admin):
    client.post("/api/v1/doctors", headers=admin["headers"], json=_payload(client, admin))
    r = client.get("/api/v1/doctors", headers=admin["headers"], params={"keyword": "张伟"})
    assert r.status_code == 200
    assert r.json()["total"] == 1
    assert r.json()["items"][0]["department_name"] == "内科"
    r = client.get("/api/v1/doctors", headers=admin["headers"], params={"keyword": "不存在"})
    assert r.json()["total"] == 0


def test_doctors_require_permission(client, masked_user):
    r = client.get("/api/v1/doctors", headers=masked_user["headers"])
    assert r.status_code == 403
