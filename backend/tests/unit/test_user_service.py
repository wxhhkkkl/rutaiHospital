"""Unit tests: user_service FR-009 last-admin guard (409 path)."""
import pytest
from fastapi import HTTPException

from app.core.security import hash_password
from app.models.role import Role
from app.models.user import User
from app.services import user_service

pytestmark = pytest.mark.unit


def _add_admin_role(db, user: User) -> None:
    admin_role = db.query(Role).filter(Role.code == "admin").one()
    if admin_role not in user.roles:
        user.roles.append(admin_role)
        db.commit()


def test_last_admin_guard_raises_409(db):
    sys_user = db.query(User).filter(User.is_system.is_(True)).one()
    # Isolate FR-009: the seeded system user is still an admin; make a non-system
    # user the only OTHER admin so the guard is exercised on that user.
    other = User(
        username="lastadmin", display_name="末位管理员",
        password_hash=hash_password("Test12345"),
        status="enabled", is_system=False, must_change_password=False,
    )
    db.add(other)
    _add_admin_role(db, other)

    # other is not the last admin (system admin still has the role) -> no raise
    user_service._enforce_last_admin(
        db, other, status="disabled", roles=other.roles
    )

    # Now strip the system user's admin role: 'other' becomes the ONLY enabled admin
    sys_user.roles = [r for r in sys_user.roles if r.code != "admin"]
    db.commit()

    with pytest.raises(HTTPException) as exc:
        user_service._enforce_last_admin(db, other, status="disabled", roles=other.roles)
    assert exc.value.status_code == 409
