"""Contract tests: role endpoints (contracts/api.md §角色). T025."""
import pytest

pytestmark = pytest.mark.contract

ROLE_PAYLOAD = {
    "name": "门诊医生",
    "code": "doctor",
    "description": "门诊科室医生",
    "data_visibility_level": "masked",
    "permission_codes": ["patient.view"],
}


def test_list_permissions(client, admin):
    r = client.get("/api/v1/permissions", headers=admin["headers"])
    assert r.status_code == 200, r.text
    modules = r.json()
    assert "patient" in modules and "view" in modules["patient"]
    assert "audit" in modules and modules["audit"] == ["view"]


def test_create_role(client, admin):
    r = client.post("/api/v1/roles", headers=admin["headers"], json=ROLE_PAYLOAD)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["is_system"] is False
    assert body["status"] == "enabled"
    assert set(body["permission_codes"]) == {"patient.view"}


def test_duplicate_role_name_or_code(client, admin):
    assert client.post("/api/v1/roles", headers=admin["headers"], json=ROLE_PAYLOAD).status_code == 201
    r = client.post("/api/v1/roles", headers=admin["headers"], json=ROLE_PAYLOAD)
    assert r.status_code == 409
    r = client.post(
        "/api/v1/roles",
        headers=admin["headers"],
        json={**ROLE_PAYLOAD, "name": "其他名称", "code": "doctor"},
    )
    assert r.status_code == 409


def test_unknown_permission_code_rejected(client, admin):
    r = client.post(
        "/api/v1/roles",
        headers=admin["headers"],
        json={**ROLE_PAYLOAD, "permission_codes": ["nope.view"]},
    )
    assert r.status_code == 422


def test_list_roles_paginated(client, admin):
    r = client.get("/api/v1/roles", headers=admin["headers"])
    assert r.status_code == 200
    body = r.json()
    assert body["total"] >= 1
    assert body["page"] == 1
    assert isinstance(body["items"], list)


def test_system_role_cannot_be_disabled(client, admin):
    sys_role = _system_role(client, admin)
    r = client.patch(
        f"/api/v1/roles/{sys_role['id']}/status",
        headers=admin["headers"],
        json={"status": "disabled"},
    )
    assert r.status_code == 403


def test_system_role_cannot_lose_core_permissions(client, admin):
    sys_role = _system_role(client, admin)
    r = client.put(
        f"/api/v1/roles/{sys_role['id']}",
        headers=admin["headers"],
        json={
            "name": sys_role["name"], "code": sys_role["code"],
            "description": None, "data_visibility_level": "full",
            "permission_codes": [],
        },
    )
    assert r.status_code == 403


def test_system_role_visibility_forced_full(client, admin):
    sys_role = _system_role(client, admin)
    # detail endpoint returns permission_codes
    detail = client.get(f"/api/v1/roles/{sys_role['id']}", headers=admin["headers"]).json()
    r = client.put(
        f"/api/v1/roles/{sys_role['id']}",
        headers=admin["headers"],
        json={
            "name": detail["name"], "code": detail["code"],
            "description": None, "data_visibility_level": "masked",
            "permission_codes": detail["permission_codes"],
        },
    )
    assert r.status_code == 200
    assert r.json()["data_visibility_level"] == "full"


def test_role_requires_permission(client, masked_user):
    # masked user has only patient.view -> 403 on role module
    r = client.get("/api/v1/roles", headers=masked_user["headers"])
    assert r.status_code == 403


def _system_role(client, admin):
    r = client.get("/api/v1/roles", headers=admin["headers"])
    items = r.json()["items"]
    return next(i for i in items if i["is_system"])
