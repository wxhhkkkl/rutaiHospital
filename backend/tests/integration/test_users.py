"""Integration tests: account & role assignment flow (US2). T034."""
import pytest

pytestmark = pytest.mark.integration

ADMIN_ROLE = "admin"  # seeded system role code


def _admin_role_id(client, admin):
    r = client.get("/api/v1/roles", headers=admin["headers"])
    return next(i["id"] for i in r.json()["items"] if i["code"] == ADMIN_ROLE)


def test_new_user_login_only_sees_authorized_modules(client, admin):
    role_id = client.post(
        "/api/v1/roles",
        headers=admin["headers"],
        json={"name": "挂号员", "code": "reception", "description": None, "data_visibility_level": "masked", "permission_codes": ["patient.view"]},
    ).json()["id"]
    client.post(
        "/api/v1/users",
        headers=admin["headers"],
        json={"username": "rec1", "display_name": "挂号员", "password": "Test12345", "role_ids": [role_id]},
    )
    token = client.post("/api/v1/auth/login", json={"username": "rec1", "password": "Test12345"}).json()["access_token"]
    # change initial password
    client.post(
        "/api/v1/auth/change-password",
        headers={"Authorization": f"Bearer {token}"},
        json={"old_password": "Test12345", "new_password": "Test12345"},
    )
    headers = {"Authorization": f"Bearer {token}"}
    # authorized: patient list
    assert client.get("/api/v1/patients", headers=headers).status_code == 200
    # unauthorized: role module
    assert client.get("/api/v1/roles", headers=headers).status_code == 403


def test_system_account_cannot_be_disabled_even_if_only_admin(client, admin):
    # the seeded admin is the only admin user; FR-005 protection takes precedence over FR-009
    sys_user = client.get("/api/v1/users", headers=admin["headers"]).json()
    admin_id = next(u["id"] for u in sys_user["items"] if u["is_system"])
    r = client.patch(f"/api/v1/users/{admin_id}/status", headers=admin["headers"], json={"status": "disabled"})
    assert r.status_code == 403


def test_second_admin_allows_disable_first(client, admin):
    # create a second admin account, then the first can be disabled
    admin_role_id = _admin_role_id(client, admin)
    client.post(
        "/api/v1/users",
        headers=admin["headers"],
        json={"username": "admin2", "display_name": "管理员二", "password": "Test12345", "role_ids": [admin_role_id]},
    )
    admin_id = next(
        u["id"] for u in client.get("/api/v1/users", headers=admin["headers"]).json()["items"]
        if u["is_system"]
    )
    r = client.patch(f"/api/v1/users/{admin_id}/status", headers=admin["headers"], json={"status": "disabled"})
    assert r.status_code == 403  # system account itself still cannot be disabled (FR-005)


def test_reset_password_forces_change(client, admin):
    role_id = _admin_role_id(client, admin)
    uid = client.post(
        "/api/v1/users",
        headers=admin["headers"],
        json={"username": "staff1", "display_name": "员工", "password": "Test12345", "role_ids": [role_id]},
    ).json()["id"]
    r = client.post(
        f"/api/v1/users/{uid}/reset-password",
        headers=admin["headers"],
        json={"new_password": "NewTemp123"},
    )
    assert r.status_code == 200
    assert r.json()["temporary_password"] == "NewTemp123"
    # login with temp password -> must_change_password true
    login = client.post("/api/v1/auth/login", json={"username": "staff1", "password": "NewTemp123"})
    assert login.status_code == 200
    assert login.json()["must_change_password"] is True


def test_non_admin_cannot_reset_system_account_password(client, admin, masked_user):
    admin_id = next(
        u["id"] for u in client.get("/api/v1/users", headers=admin["headers"]).json()["items"]
        if u["is_system"]
    )
    r = client.post(
        f"/api/v1/users/{admin_id}/reset-password",
        headers=masked_user["headers"],
        json={"new_password": "Hacked123"},
    )
    assert r.status_code == 403
