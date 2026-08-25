"""Integration tests: login flow incl. lockout and forced password change (FR-015/016). T021."""
import pytest

from tests.conftest import auth_headers

pytestmark = pytest.mark.integration


def test_lockout_after_five_failures(client, db):
    for _ in range(5):
        r = client.post("/api/v1/auth/login", json={"username": "admin", "password": "BadPass1"})
        assert r.status_code == 400
    # 6th attempt, even correct password -> locked (SC-009)
    r = client.post("/api/v1/auth/login", json={"username": "admin", "password": "Admin12345"})
    assert r.status_code == 403
    assert "锁定" in r.json()["detail"]

    # unlock by clearing deadline (simulates the 15-minute expiry)
    from app.models.user import User

    user = db.query(User).filter(User.username == "admin").one()
    assert user.locked_until is not None
    user.locked_until = None
    db.commit()

    r = client.post("/api/v1/auth/login", json={"username": "admin", "password": "Admin12345"})
    assert r.status_code == 200


def test_forced_password_change_flow(client):
    login = client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "Admin12345"}
    ).json()
    token = login["access_token"]
    assert login["must_change_password"] is True

    # cannot operate before changing (edge case)
    assert client.get("/api/v1/roles", headers=auth_headers(token)).status_code == 403

    r = client.post(
        "/api/v1/auth/change-password",
        headers=auth_headers(token),
        json={"old_password": "Admin12345", "new_password": "Admin123456"},
    )
    assert r.status_code == 204

    # now the same token works
    assert client.get("/api/v1/roles", headers=auth_headers(token)).status_code == 200
