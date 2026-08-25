"""Integration tests: role management flow (US1). T026."""
import pytest

pytestmark = pytest.mark.integration

ROLE_PAYLOAD = {
    "name": "门诊医生",
    "code": "doctor",
    "description": "门诊科室医生",
    "data_visibility_level": "masked",
    "permission_codes": ["patient.view"],
}


def test_full_role_lifecycle(client, admin):
    # create
    r = client.post("/api/v1/roles", headers=admin["headers"], json=ROLE_PAYLOAD)
    assert r.status_code == 201
    role_id = r.json()["id"]

    # get detail
    r = client.get(f"/api/v1/roles/{role_id}", headers=admin["headers"])
    assert r.status_code == 200
    assert r.json()["user_count"] == 0

    # edit permission set
    r = client.put(
        f"/api/v1/roles/{role_id}",
        headers=admin["headers"],
        json={**ROLE_PAYLOAD, "permission_codes": ["patient.view", "patient.edit"]},
    )
    assert r.status_code == 200
    assert set(r.json()["permission_codes"]) == {"patient.view", "patient.edit"}

    # disable
    r = client.patch(
        f"/api/v1/roles/{role_id}/status",
        headers=admin["headers"],
        json={"status": "disabled"},
    )
    assert r.status_code == 200
    assert r.json()["status"] == "disabled"


def test_disable_role_in_use_requires_confirm(client, admin):
    r = client.post("/api/v1/roles", headers=admin["headers"], json=ROLE_PAYLOAD)
    role_id = r.json()["id"]
    # create an enabled user with this role
    r = client.post(
        "/api/v1/users",
        headers=admin["headers"],
        json={"username": "doc1", "display_name": "张医生", "password": "Test12345", "role_ids": [role_id]},
    )
    assert r.status_code == 201

    r = client.patch(
        f"/api/v1/roles/{role_id}/status",
        headers=admin["headers"],
        json={"status": "disabled"},
    )
    assert r.status_code == 409  # still in use by enabled account


def test_role_permission_takes_effect(client, admin, masked_user):
    """Masked user only has patient.view -> cannot call patient.create (403)."""
    r = client.post(
        "/api/v1/patients",
        headers=masked_user["headers"],
        json={"name": "李芳"},
    )
    assert r.status_code == 403
