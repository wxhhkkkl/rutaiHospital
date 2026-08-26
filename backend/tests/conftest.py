"""Test fixtures: in-memory SQLite DB, dependency overrides, auth helpers."""
import os

os.environ["AUTO_CREATE_TABLES"] = "false"  # prevent real-engine startup on TestClient

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401  - register all tables
from app.core.db import Base, get_db
from app.main import app
from app.seed import seed
from app.core.config import settings

test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db

DEFAULT_ADMIN = settings.default_admin_username
DEFAULT_PASSWORD = settings.default_admin_password


@pytest.fixture(scope="session", autouse=True)
def setup_schema():
    Base.metadata.create_all(bind=test_engine)
    yield


@pytest.fixture()
def db(setup_schema):
    """Fresh schema + seed per test."""
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    session = TestingSessionLocal()
    seed(session)
    yield session
    session.close()


@pytest.fixture()
def client(db):
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def admin(client):
    """Authenticated system-admin client after mandatory password change (FR-016)."""
    login = client.post(
        "/api/v1/auth/login",
        json={"username": DEFAULT_ADMIN, "password": DEFAULT_PASSWORD},
    )
    assert login.status_code == 200, login.text
    token = login.json()["access_token"]
    new_password = "Admin123456"
    r = client.post(
        "/api/v1/auth/change-password",
        headers={"Authorization": f"Bearer {token}"},
        json={"old_password": DEFAULT_PASSWORD, "new_password": new_password},
    )
    assert r.status_code == 204, r.text
    return {"token": token, "headers": {"Authorization": f"Bearer {token}"}}


def auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _make_user(client, db, *, username: str, display_name: str, role_code: str,
               visibility: str, permission_code: str):
    """Create role + user directly in DB, authenticate via API (password changed)."""
    from app.core.security import hash_password
    from app.models.permission import Permission
    from app.models.role import Role
    from app.models.user import User

    perm = db.query(Permission).filter(Permission.code == permission_code).one()
    role = Role(
        name=display_name + "角色", code=role_code,
        data_visibility_level=visibility, status="enabled",
    )
    role.permissions = [perm]
    db.add(role)
    user = User(
        username=username, display_name=display_name,
        password_hash=hash_password("Test12345"),
        status="enabled", is_system=False, must_change_password=True,
    )
    user.roles = [role]
    db.add(user)
    db.commit()

    login = client.post(
        "/api/v1/auth/login", json={"username": username, "password": "Test12345"}
    )
    assert login.status_code == 200, login.text
    token = login.json()["access_token"]
    r = client.post(
        "/api/v1/auth/change-password",
        headers=auth_headers(token),
        json={"old_password": "Test12345", "new_password": "Test12345"},
    )
    assert r.status_code == 204, r.text
    return {"token": token, "headers": auth_headers(token), "role_code": role_code}


@pytest.fixture()
def masked_user(client, db):
    """patient.view only, masked visibility (FR-017)."""
    return _make_user(
        client, db, username="masked1", display_name="挂号员",
        role_code="masked_role", visibility="masked", permission_code="patient.view",
    )


@pytest.fixture()
def full_user(client, db):
    """patient.view only, full visibility."""
    return _make_user(
        client, db, username="full1", display_name="主任",
        role_code="full_role", visibility="full", permission_code="patient.view",
    )


_fixture_counter = 0


def _make_department(client, admin, name: str):
    r = client.post("/api/v1/departments", headers=admin["headers"], json={"name": name})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _make_online_doctor(client, admin, *, name: str = "值班医生", can_online: bool = True):
    global _fixture_counter
    _fixture_counter += 1
    dept_id = _make_department(client, admin, name=f"在线科{_fixture_counter}")
    r = client.post(
        "/api/v1/doctors",
        headers=admin["headers"],
        json={
            "name": name, "department_id": dept_id,
            "license_no": f"OL{_fixture_counter:06d}", "can_online": can_online,
        },
    )
    assert r.status_code == 201, r.text
    return r.json()


@pytest.fixture()
def online_doctor(client, admin):
    """An online-consultation-capable doctor record."""
    return _make_online_doctor(client, admin)


@pytest.fixture()
def doctor_user(client, db, admin):
    """A user account linked to an online doctor, with workbench.view permission."""
    from app.models.doctor import Doctor
    from app.models.permission import Permission
    from app.models.role import Role

    perms = db.query(Permission).filter(
        Permission.code.in_(["workbench.view", "consultation.view"])
    ).all()
    role = Role(name="医生角色", code="doctor_role", data_visibility_level="masked", status="enabled")
    role.permissions = list(perms)
    db.add(role)
    db.commit()
    db.refresh(role)

    doctor = _make_online_doctor(client, admin, name="工作台医生")
    r = client.post(
        "/api/v1/users",
        headers=admin["headers"],
        json={"username": "doc_user", "display_name": "工作台医生", "password": "Test12345", "role_ids": [role.id]},
    )
    assert r.status_code == 201, r.text
    user_id = r.json()["id"]
    d = db.get(Doctor, doctor["id"])
    d.account_id = user_id
    db.commit()
    token = client.post(
        "/api/v1/auth/login", json={"username": "doc_user", "password": "Test12345"}
    ).json()["access_token"]
    r = client.post(
        "/api/v1/auth/change-password",
        headers=auth_headers(token),
        json={"old_password": "Test12345", "new_password": "Test12345"},
    )
    assert r.status_code == 204, r.text
    return {"doctor_id": doctor["id"], "headers": auth_headers(token)}


@pytest.fixture()
def patient_id(client, admin):
    r = client.post("/api/v1/patients", headers=admin["headers"], json={"name": "患者甲"})
    assert r.status_code == 201, r.text
    return r.json()["id"]
