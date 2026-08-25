"""Contract tests: auth endpoints (contracts/api.md §认证). T020."""
import pytest

from tests.conftest import auth_headers

pytestmark = pytest.mark.contract


def test_login_success(client):
    r = client.post("/api/v1/auth/login", json={"username": "admin", "password": "Admin12345"})
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["access_token"]
    assert data["token_type"] == "bearer"
    assert data["expires_in"] > 0
    assert data["user"]["username"] == "admin"
    assert "role.view" in data["permissions"]
    assert data["must_change_password"] is True


def test_login_unknown_user(client):
    r = client.post("/api/v1/auth/login", json={"username": "nobody", "password": "X"})
    assert r.status_code == 401


def test_login_wrong_password(client):
    r = client.post("/api/v1/auth/login", json={"username": "admin", "password": "Wrong12345"})
    assert r.status_code == 400


def test_login_disabled_account(client, db):
    from app.models.user import User

    db.query(User).filter(User.username == "admin").one().status = "disabled"
    db.commit()
    r = client.post("/api/v1/auth/login", json={"username": "admin", "password": "Admin12345"})
    assert r.status_code == 403


def test_me_requires_token(client):
    assert client.get("/api/v1/auth/me").status_code == 401


def test_me_with_token(client, admin):
    r = client.get("/api/v1/auth/me", headers=admin["headers"])
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["username"] == "admin"
    assert "patient.view" in body["permissions"]


def test_change_password_wrong_old(client, admin):
    r = client.post(
        "/api/v1/auth/change-password",
        headers=admin["headers"],
        json={"old_password": "wrong", "new_password": "NewPass123"},
    )
    assert r.status_code == 400


def test_change_password_weak_new(client, admin):
    r = client.post(
        "/api/v1/auth/change-password",
        headers=admin["headers"],
        json={"old_password": "Admin123456", "new_password": "short"},
    )
    assert r.status_code == 400
    # digits-only also rejected (must contain letters AND digits, FR-014)
    r = client.post(
        "/api/v1/auth/change-password",
        headers=admin["headers"],
        json={"old_password": "Admin123456", "new_password": "1234567890"},
    )
    assert r.status_code == 400


def test_must_change_password_blocks_operations(client):
    token = client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "Admin12345"}
    ).json()["access_token"]
    r = client.get("/api/v1/roles", headers=auth_headers(token))
    assert r.status_code == 403
