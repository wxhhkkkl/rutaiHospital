"""Contract tests: user endpoints (contracts/api.md §账户). T033."""
import pytest

pytestmark = pytest.mark.contract

USER_PAYLOAD = {"username": "reception1", "display_name": "挂号员一号", "password": "Test12345", "role_ids": []}


def _role_id(client, admin, name="挂号员", code="reception"):
    r = client.post(
        "/api/v1/roles",
        headers=admin["headers"],
        json={"name": name, "code": code, "description": None, "data_visibility_level": "masked", "permission_codes": ["patient.view"]},
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


def test_create_user(client, admin):
    role_id = _role_id(client, admin)
    r = client.post("/api/v1/users", headers=admin["headers"], json={**USER_PAYLOAD, "role_ids": [role_id]})
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["username"] == "reception1"
    assert body["must_change_password"] is True  # FR-016
    assert role_id in body["role_ids"]


def test_duplicate_username(client, admin):
    assert client.post("/api/v1/users", headers=admin["headers"], json=USER_PAYLOAD).status_code == 201
    r = client.post("/api/v1/users", headers=admin["headers"], json=USER_PAYLOAD)
    assert r.status_code == 409


def test_weak_password_rejected(client, admin):
    r = client.post(
        "/api/v1/users",
        headers=admin["headers"],
        json={**USER_PAYLOAD, "password": "short"},
    )
    assert r.status_code == 400


def test_system_account_cannot_be_disabled(client, admin):
    sys_user = _system_user(client, admin)
    r = client.patch(
        f"/api/v1/users/{sys_user['id']}/status",
        headers=admin["headers"],
        json={"status": "disabled"},
    )
    assert r.status_code == 403


def test_system_account_cannot_remove_admin_role(client, admin):
    sys_user = _system_user(client, admin)
    # system account's only role is admin; remove it -> 403
    r = client.put(
        f"/api/v1/users/{sys_user['id']}",
        headers=admin["headers"],
        json={"display_name": sys_user["display_name"], "status": "enabled", "role_ids": []},
    )
    assert r.status_code == 403


def test_users_require_permission(client, masked_user):
    r = client.get("/api/v1/users", headers=masked_user["headers"])
    assert r.status_code == 403


def _system_user(client, admin):
    r = client.get("/api/v1/users", headers=admin["headers"])
    return next(u for u in r.json()["items"] if u["is_system"])
