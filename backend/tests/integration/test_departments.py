"""Integration tests: department management flow (科室管理)."""
import pytest

pytestmark = pytest.mark.integration


def test_department_crud_and_disable(client, admin):
    # create
    r = client.post("/api/v1/departments", headers=admin["headers"], json={"name": "内科", "his_id": "HIS-D1"})
    assert r.status_code == 201
    dept_id = r.json()["id"]

    # get
    r = client.get(f"/api/v1/departments/{dept_id}", headers=admin["headers"])
    assert r.status_code == 200
    assert r.json()["name"] == "内科"

    # edit
    r = client.put(
        f"/api/v1/departments/{dept_id}",
        headers=admin["headers"],
        json={"name": "呼吸内科", "his_id": "HIS-D1"},
    )
    assert r.status_code == 200
    assert r.json()["name"] == "呼吸内科"

    # disable
    r = client.patch(f"/api/v1/departments/{dept_id}/status", headers=admin["headers"], json={"status": "disabled"})
    assert r.status_code == 200
    assert r.json()["status"] == "disabled"


def test_doctor_refers_to_department(client, admin):
    dept = client.post("/api/v1/departments", headers=admin["headers"], json={"name": "儿科"}).json()
    doc = client.post(
        "/api/v1/doctors",
        headers=admin["headers"],
        json={"name": "王医生", "department_id": dept["id"], "license_no": "L0001"},
    ).json()
    assert doc["department_name"] == "儿科"

    # disabling a department does not delete doctors; doctor still resolves
    client.patch(f"/api/v1/departments/{dept['id']}/status", headers=admin["headers"], json={"status": "disabled"})
    r = client.get(f"/api/v1/doctors/{doc['id']}", headers=admin["headers"])
    assert r.status_code == 200
    assert r.json()["department_name"] == "儿科"
