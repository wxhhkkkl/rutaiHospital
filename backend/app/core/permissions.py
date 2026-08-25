"""RBAC permission enforcement (FR-006). Module × action via FastAPI dependency."""
from fastapi import Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.core.db import get_db
from app.models.associations import role_permission, user_role
from app.models.permission import Permission
from app.models.role import Role
from app.models.user import User


def get_user_permissions(db: Session, user: User) -> set[str]:
    """Effective permission codes for a user (enabled roles only)."""
    role_ids = db.execute(
        select(Role.id).where(
            Role.status == "enabled",
            Role.id.in_(select(user_role.c.role_id).where(user_role.c.user_id == user.id)),
        )
    ).scalars().all()
    if not role_ids:
        return set()
    codes = db.execute(
        select(Permission.code)
        .join(role_permission, role_permission.c.permission_id == Permission.id)
        .where(role_permission.c.role_id.in_(role_ids))
    ).scalars().all()
    return set(codes)


def require_permission(code: str):
    def checker(
        user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> User:
        if code not in get_user_permissions(db, user):
            raise HTTPException(status_code=403, detail="无权限执行该操作")
        return user

    return checker
