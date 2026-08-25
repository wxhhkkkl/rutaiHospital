"""User account management (US2, FR-004/005/009). No hard delete - disable only."""
import secrets
import string

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.pagination import paginate
from app.core.security import check_password_policy, hash_password
from app.models.role import Role
from app.models.user import User
from app.services import audit_service

ADMIN_ROLE_CODE = "admin"


def _has_admin_role(user: User) -> bool:
    return any(r.code == ADMIN_ROLE_CODE for r in user.roles)


def _count_enabled_admin_users(db: Session, exclude_user_id: int | None = None) -> int:
    stmt = (
        select(User.id)
        .join(User.roles)
        .where(Role.code == ADMIN_ROLE_CODE, User.status == "enabled")
    )
    if exclude_user_id is not None:
        stmt = stmt.where(User.id != exclude_user_id)
    return len(db.execute(stmt).scalars().all())


def _resolve_roles(db: Session, role_ids: list[int]) -> list[Role]:
    if not role_ids:
        return []
    roles = db.execute(select(Role).where(Role.id.in_(role_ids))).scalars().all()
    if len(roles) != len(set(role_ids)):
        raise HTTPException(status_code=422, detail="包含不存在的角色")
    return list(roles)


def list_users(db: Session, *, keyword: str | None = None, page: int = 1, page_size: int = 20):
    stmt = select(User)
    if keyword:
        like = f"%{keyword}%"
        stmt = stmt.where(User.username.like(like) | User.display_name.like(like))
    stmt = stmt.order_by(User.id)
    rows, total = paginate(db, stmt, page, page_size)
    return rows, total


def get_user(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="账户不存在")
    return user


def create_user(
    db: Session,
    *,
    username: str,
    display_name: str,
    password: str,
    role_ids: list[int],
    actor: User,
) -> User:
    if db.execute(select(User.id).where(User.username == username)).first():
        raise HTTPException(status_code=409, detail="用户名已存在")
    ok, msg = check_password_policy(password)
    if not ok:
        raise HTTPException(status_code=400, detail=msg)
    user = User(
        username=username,
        display_name=display_name,
        password_hash=hash_password(password),
        status="enabled",
        is_system=False,
        must_change_password=True,  # FR-016
    )
    user.roles = _resolve_roles(db, role_ids)
    db.add(user)
    db.flush()
    audit_service.write_audit(
        db, actor=actor, module="user", action="create", target_type="user",
        target_id=user.id, changes={"after": {"username": username, "display_name": display_name}},
    )
    db.commit()
    db.refresh(user)
    return user


def update_user(
    db: Session,
    user: User,
    *,
    display_name: str,
    status: str,
    role_ids: list[int],
    actor: User,
) -> User:
    new_roles = _resolve_roles(db, role_ids)
    _enforce_protections(db, user, status=status, new_roles=new_roles)

    old_status = user.status
    user.display_name = display_name
    user.status = status
    user.roles = new_roles
    audit_service.write_audit(
        db, actor=actor, module="user", action="edit", target_type="user",
        target_id=user.id,
        changes={"before": {"status": old_status}, "after": {"status": status}},
    )
    db.commit()
    db.refresh(user)
    return user


def set_user_status(db: Session, user: User, *, status: str, actor: User) -> User:
    if user.is_system and status == "disabled":
        raise HTTPException(status_code=403, detail="系统内置账户不可停用")
    _enforce_last_admin(db, user, status=status, roles=user.roles)
    old_status = user.status
    user.status = status
    audit_service.write_audit(
        db, actor=actor, module="user", action="disable" if status == "disabled" else "enable",
        target_type="user", target_id=user.id,
        changes={"before": {"status": old_status}, "after": {"status": status}},
    )
    db.commit()
    db.refresh(user)
    return user


def reset_password(db: Session, user: User, *, new_password: str | None, actor: User) -> str:
    if user.is_system and not _has_admin_role(actor):
        raise HTTPException(status_code=403, detail="仅系统管理员角色可重置内置管理员账户密码")
    password = new_password or _generate_temp_password()
    ok, msg = check_password_policy(password)
    if not ok:
        raise HTTPException(status_code=400, detail=msg)
    user.password_hash = hash_password(password)
    user.must_change_password = True  # FR-016
    audit_service.write_audit(
        db, actor=actor, module="user", action="reset_password", target_type="user",
        target_id=user.id,
    )
    db.commit()
    return password


def _enforce_protections(db: Session, user: User, *, status: str, new_roles: list[Role]) -> None:
    if user.is_system:
        if status == "disabled":
            raise HTTPException(status_code=403, detail="系统内置账户不可停用")
        if _has_admin_role(user) and not any(r.code == ADMIN_ROLE_CODE for r in new_roles):
            raise HTTPException(status_code=403, detail="系统内置账户不可解除其系统管理员角色")
    _enforce_last_admin(db, user, status=status, roles=new_roles)


def _enforce_last_admin(db: Session, user: User, *, status: str, roles: list[Role]) -> None:
    """FR-009: at least one enabled account with system-admin role must remain."""
    had_admin = _has_admin_role(user) and user.status == "enabled"
    will_have_admin = status == "enabled" and any(r.code == ADMIN_ROLE_CODE for r in roles)
    if had_admin and not will_have_admin:
        if _count_enabled_admin_users(db, exclude_user_id=user.id) == 0:
            raise HTTPException(
                status_code=409, detail="至少需保留一个具有系统管理权限的账户"
            )


def _generate_temp_password(length: int = 10) -> str:
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))
