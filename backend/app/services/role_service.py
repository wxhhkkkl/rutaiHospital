"""Role management (US1, FR-001/002/003). No hard delete - disable only."""
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.pagination import paginate
from app.models.permission import Permission
from app.models.role import Role
from app.models.user import User
from app.services import audit_service

CORE_PERMISSIONS = {"role", "user", "audit"}  # modules whose perms cannot be stripped from system role


def _get_permission_codes(role: Role) -> set[str]:
    return {p.code for p in role.permissions}


def list_roles(db: Session, *, keyword: str | None = None, page: int = 1, page_size: int = 20):
    stmt = select(Role)
    if keyword:
        like = f"%{keyword}%"
        stmt = stmt.where(Role.name.like(like) | Role.code.like(like))
    stmt = stmt.order_by(Role.id)
    rows, total = paginate(db, stmt, page, page_size)
    return rows, total


def get_role(db: Session, role_id: int) -> Role:
    role = db.get(Role, role_id)
    if role is None:
        raise HTTPException(status_code=404, detail="角色不存在")
    return role


def create_role(
    db: Session,
    *,
    name: str,
    code: str,
    description: str | None,
    data_visibility_level: str,
    permission_codes: list[str],
    actor: User,
) -> Role:
    if db.execute(select(Role.id).where((Role.name == name) | (Role.code == code))).first():
        raise HTTPException(status_code=409, detail="角色名称或编码已存在")
    role = Role(
        name=name,
        code=code,
        description=description,
        is_system=False,
        data_visibility_level=data_visibility_level,
        status="enabled",
    )
    db.add(role)
    db.flush()
    role.permissions = _resolve_permissions(db, permission_codes)
    db.add(role)
    audit_service.write_audit(
        db, actor=actor, module="role", action="create", target_type="role",
        target_id=role.id, changes={"after": {"name": name, "code": code}},
    )
    db.commit()
    db.refresh(role)
    return role


def update_role(
    db: Session,
    role: Role,
    *,
    name: str,
    code: str,
    description: str | None,
    data_visibility_level: str,
    permission_codes: list[str],
    actor: User,
) -> Role:
    dup = db.execute(
        select(Role.id).where(Role.id != role.id, (Role.name == name) | (Role.code == code))
    ).first()
    if dup:
        raise HTTPException(status_code=409, detail="角色名称或编码已存在")

    old_codes = _get_permission_codes(role)
    new_codes = set(permission_codes)
    if role.is_system:
        # FR-002 downgrade protection: cannot strip core-module permissions from system role
        removed = old_codes - new_codes
        removed_modules = {c.split(".")[0] for c in removed}
        if removed_modules & CORE_PERMISSIONS:
            raise HTTPException(
                status_code=403, detail="系统内置角色的核心权限不可移除（不可降权）"
            )
        data_visibility_level = "full"  # system role is always full visibility (FR-017)

    role.name = name
    role.code = code
    role.description = description
    role.data_visibility_level = data_visibility_level
    role.permissions = _resolve_permissions(db, new_codes)
    audit_service.write_audit(
        db, actor=actor, module="role", action="edit", target_type="role",
        target_id=role.id,
        changes={"before": {"name": name}, "after": {"name": name, "code": code}},
    )
    db.commit()
    db.refresh(role)
    return role


def set_role_status(db: Session, role: Role, *, status: str, actor: User) -> Role:
    if role.is_system and status == "disabled":
        raise HTTPException(status_code=403, detail="系统内置角色不可停用")
    if status == "disabled":
        # Role still assigned to enabled users requires confirmation (US1 scenario 4)
        active = db.execute(
            select(User.id)
            .join(Role.users)
            .where(Role.id == role.id, User.status == "enabled")
        ).first()
        if active:
            raise HTTPException(
                status_code=409, detail="该角色仍被启用中的账户使用，请确认后再次操作"
            )
    role.status = status
    audit_service.write_audit(
        db, actor=actor, module="role", action="disable" if status == "disabled" else "enable",
        target_type="role", target_id=role.id, changes={"after": {"status": status}},
    )
    db.commit()
    db.refresh(role)
    return role


def _resolve_permissions(db: Session, codes: list[str]) -> list[Permission]:
    if not codes:
        return []
    perms = db.execute(select(Permission).where(Permission.code.in_(codes))).scalars().all()
    found = {p.code for p in perms}
    missing = set(codes) - found
    if missing:
        raise HTTPException(status_code=422, detail=f"未知权限编码: {sorted(missing)}")
    return list(perms)
