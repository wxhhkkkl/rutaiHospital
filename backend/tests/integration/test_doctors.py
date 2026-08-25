"""Integration tests: doctor management flow (医生管理 + 科室归属)."""
import pytest

pytestmark = pytest.mark.integration


def _make_dept(client, admin, name="内科"):
    r = client.post("/api/v1/departments", headers=admin["headers"], json={"name": name})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def test_doctor_crud_and_disable(client, admin):
    dept_id = _make_dept(client, admin)
    payload = {
        "name": "张伟", "department_id": dept_id, "title": "副主任医师",
        "license_no": "1101000001", "phone": "13800000000", "account_id": None, "his_id": None,
    }
    r = client.post("/api/v1/doctors", headers=admin["headers"], json=payload)
    assert r.status_code == 201
    doc_id = r.json()["id"]

    # read
    r = client.get(f"/api/v1/doctors/{doc_id}", headers=admin["headers"])
    assert r.status_code == 200
    assert r.json()["department_name"] == "内科"

    # edit (move to another department)
    dept2 = _make_dept(client, admin, name="心血管内科")
    r = client.put(
        f"/api/v1/doctors/{doc_id}",
        headers=admin["headers"],
        json={**payload, "department_id": dept2, "title": "主任医师"},
    )
    assert r.status_code == 200
    assert r.json()["department_name"] == "心血管内科"

    # disable
    r = client.patch(f"/api/v1/doctors/{doc_id}/status", headers=admin["headers"], json={"status": "disabled"})
    assert r.status_code == 200
    assert r.json()["status"] == "disabled"


def test_duplicate_license_conflicts_on_update(client, admin):
    dept_id = _make_dept(client, admin)
    payload_a = {"name": "张伟", "department_id": dept_id, "license_no": "1101000001"}
    payload_b = {"name": "李四", "department_id": dept_id, "license_no": "1101000002"}
    id_a = client.post("/api/v1/doctors", headers=admin["headers"], json=payload_a).json()["id"]
    id_b = client.post("/api/v1/doctors", headers=admin["headers"], json=payload_b).json()["id"]
    r = client.put(
        f"/api/v1/doctors/{id_b}",
        headers=admin["headers"],
        json={**payload_b, "license_no": "1101000001"},
    )
    assert r.status_code == 409
