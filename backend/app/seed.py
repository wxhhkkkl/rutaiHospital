"""Seed script: permission registry + default system admin role/account (research §8).

Idempotent - safe to run repeatedly. Default admin account requires password change
on first login (FR-016).
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.db import Base, SessionLocal, engine
from app.core.security import hash_password
from app.models import Permission, Role, User

PERMISSION_MATRIX = {
    "role": ["view", "create", "edit", "disable"],
    "user": ["view", "create", "edit", "disable"],
    "department": ["view", "create", "edit", "disable"],
    "doctor": ["view", "create", "edit", "disable"],
    "patient": ["view", "create", "edit", "disable"],
    "schedule": ["view", "create", "edit", "disable"],
    "consultation": ["view", "create", "edit", "disable"],
    "workbench": ["view"],
    "audit": ["view"],
}


def seed(db: Session) -> None:
    # 1. Permissions
    perms: dict[str, Permission] = {}
    for module, actions in PERMISSION_MATRIX.items():
        for action in actions:
            code = f"{module}.{action}"
            p = db.execute(select(Permission).where(Permission.code == code)).scalar_one_or_none()
            if p is None:
                p = Permission(name=f"{module}.{action}", code=code, module=module, action=action)
                db.add(p)
                db.flush()
            perms[code] = p

    # 2. System admin role (all permissions, full visibility - FR-002/017)
    admin_role = db.execute(select(Role).where(Role.code == "admin")).scalar_one_or_none()
    if admin_role is None:
        admin_role = Role(
            name="系统管理员", code="admin", description="系统内置管理员",
            is_system=True, data_visibility_level="full", status="enabled",
        )
        db.add(admin_role)
        db.flush()
    admin_role.permissions = list(perms.values())

    # 3. Default system admin account (FR-005/016)
    admin_user = db.execute(
        select(User).where(User.username == settings.default_admin_username)
    ).scalar_one_or_none()
    if admin_user is None:
        admin_user = User(
            username=settings.default_admin_username,
            display_name="系统管理员",
            password_hash=hash_password(settings.default_admin_password),
            status="enabled",
            is_system=True,
            must_change_password=True,
        )
        db.add(admin_user)
        db.flush()
    if admin_role not in admin_user.roles:
        admin_user.roles.append(admin_role)

    db.commit()
    print(
        f"[seed] admin account ready: '{settings.default_admin_username}' "
        f"(initial password: {settings.default_admin_password}, must change on first login)"
    )


def main() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed(db)


if __name__ == "__main__":
    main()
