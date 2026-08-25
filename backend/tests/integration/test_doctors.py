"""Integration tests: doctor management flow (US3). T040."""
import pytest

pytestmark = pytest.mark.integration


def test_doctor_crud_and_disable(client, admin):
    # create
    r = client.post(
        "/api/v1/doctors",
        headers=admin["headers"],
        json={"name": "张伟", "department": "内科", "title": "副主任医师", "license_no": "1101000001", "phone": "13800000000", "account_id": None},
    )
    assert r.status_code == 201
    doc_id = r.json()["id"]

    # read
    r = client.get(f"/api/v1/doctors/{doc_id}", headers=admin["headers"])
    assert r.status_code == 200
    assert r.json()["department"] == "内科"

    # edit
    r = client.put(
        f"/api/v1/doctors/{doc_id}",
        headers=admin["headers"],
        json={"name": "张伟", "department": "心血管内科", "title": "主任医师", "license_no": "1101000001", "phone": "13900000000", "account_id": None},
    )
    assert r.status_code == 200
    assert r.json()["department"] == "心血管内科"

    # disable (soft-delete semantics)
    r = client.patch(f"/api/v1/doctors/{doc_id}/status", headers=admin["headers"], json={"status": "disabled"})
    assert r.status_code == 200
    assert r.json()["status"] == "disabled"


def test_duplicate_license_conflicts_on_update(client, admin):
    payload_a = {"name": "张伟", "department": "内科", "license_no": "1101000001"}
    payload_b = {"name": "李四", "department": "外科", "license_no": "1101000002"}
    id_a = client.post("/api/v1/doctors", headers=admin["headers"], json=payload_a).json()["id"]
    id_b = client.post("/api/v1/doctors", headers=admin["headers"], json=payload_b).json()["id"]
    r = client.put(
        f"/api/v1/doctors/{id_b}",
        headers=admin["headers"],
        json={**payload_b, "license_no": "1101000001"},
    )
    assert r.status_code == 409
