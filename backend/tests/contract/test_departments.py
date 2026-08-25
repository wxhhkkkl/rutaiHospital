"""Contract tests: department endpoints (科室管理)."""
import pytest

pytestmark = pytest.mark.contract


def test_create_department(client, admin):
    r = client.post("/api/v1/departments", headers=admin["headers"], json={"name": "内科", "his_id": "HIS-DEPT-01"})
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["name"] == "内科"
    assert body["his_id"] == "HIS-DEPT-01"
    assert body["status"] == "enabled"


def test_duplicate_name(client, admin):
    assert client.post("/api/v1/departments", headers=admin["headers"], json={"name": "内科"}).status_code == 201
    r = client.post("/api/v1/departments", headers=admin["headers"], json={"name": "内科"})
    assert r.status_code == 409


def test_duplicate_his_id(client, admin):
    assert client.post("/api/v1/departments", headers=admin["headers"], json={"name": "内科", "his_id": "D1"}).status_code == 201
    r = client.post("/api/v1/departments", headers=admin["headers"], json={"name": "外科", "his_id": "D1"})
    assert r.status_code == 409


def test_list_departments_search(client, admin):
    client.post("/api/v1/departments", headers=admin["headers"], json={"name": "内科"})
    r = client.get("/api/v1/departments", headers=admin["headers"], params={"keyword": "内科"})
    assert r.status_code == 200
    assert r.json()["total"] == 1
    r = client.get("/api/v1/departments", headers=admin["headers"], params={"keyword": "不存在"})
    assert r.json()["total"] == 0


def test_departments_require_permission(client, masked_user):
    r = client.get("/api/v1/departments", headers=masked_user["headers"])
    assert r.status_code == 403  # masked user lacks department.view


def test_department_requires_permission_for_create(client, masked_user):
    r = client.post("/api/v1/departments", headers=masked_user["headers"], json={"name": "内科"})
    assert r.status_code == 403
