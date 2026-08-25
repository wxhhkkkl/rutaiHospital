"""Role & permission endpoints (contracts §角色)."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.permissions import require_permission
from app.models.user import User
from app.schemas import Page, RoleCreate, RoleDetail, RoleItem, RoleStatusUpdate, RoleUpdate
from app.services import permission_service, role_service

router = APIRouter(tags=["roles"])


@router.get("/permissions")
def list_permissions(
    _: User = Depends(require_permission("role.view")),
    db: Session = Depends(get_db),
):
    return permission_service.list_permissions(db)


@router.get("/roles", response_model=Page)
def list_roles(
    keyword: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _: User = Depends(require_permission("role.view")),
    db: Session = Depends(get_db),
):
    rows, total = role_service.list_roles(db, keyword=keyword, page=page, page_size=page_size)
    return Page(
        items=[RoleItem.model_validate(r) for r in rows],
        total=total, page=page, page_size=page_size,
    )


@router.post("/roles", response_model=RoleDetail, status_code=201)
def create_role(
    body: RoleCreate,
    user: User = Depends(require_permission("role.create")),
    db: Session = Depends(get_db),
):
    role = role_service.create_role(
        db, name=body.name, code=body.code, description=body.description,
        data_visibility_level=body.data_visibility_level,
        permission_codes=body.permission_codes, actor=user,
    )
    return _to_detail(role)


@router.get("/roles/{role_id}", response_model=RoleDetail)
def get_role(
    role_id: int,
    _: User = Depends(require_permission("role.view")),
    db: Session = Depends(get_db),
):
    return _to_detail(role_service.get_role(db, role_id))


@router.put("/roles/{role_id}", response_model=RoleDetail)
def update_role(
    role_id: int,
    body: RoleUpdate,
    user: User = Depends(require_permission("role.edit")),
    db: Session = Depends(get_db),
):
    role = role_service.update_role(
        db, role_service.get_role(db, role_id),
        name=body.name, code=body.code, description=body.description,
        data_visibility_level=body.data_visibility_level,
        permission_codes=body.permission_codes, actor=user,
    )
    return _to_detail(role)


@router.patch("/roles/{role_id}/status", response_model=RoleDetail)
def set_role_status(
    role_id: int,
    body: RoleStatusUpdate,
    user: User = Depends(require_permission("role.disable")),
    db: Session = Depends(get_db),
):
    role = role_service.set_role_status(
        db, role_service.get_role(db, role_id), status=body.status, actor=user
    )
    return _to_detail(role)


def _to_detail(role) -> RoleDetail:
    detail = RoleDetail(
        id=role.id,
        name=role.name,
        code=role.code,
        description=role.description,
        is_system=role.is_system,
        data_visibility_level=role.data_visibility_level,
        status=role.status,
        permission_codes=sorted(p.code for p in role.permissions),
        user_count=len(role.users),
    )
    return detail
