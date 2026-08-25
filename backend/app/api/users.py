"""User account endpoints (contracts §账户)."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.permissions import require_permission
from app.models.user import User
from app.schemas import (
    Page,
    ResetPasswordRequest,
    ResetPasswordResponse,
    UserCreate,
    UserItem,
    UserStatusUpdate,
    UserUpdate,
)
from app.services import user_service

router = APIRouter(tags=["users"])


def _to_item(user: User) -> UserItem:
    return UserItem(
        id=user.id,
        username=user.username,
        display_name=user.display_name,
        status=user.status,
        is_system=user.is_system,
        must_change_password=user.must_change_password,
        locked_until=user.locked_until,
        role_ids=[r.id for r in user.roles],
        created_at=user.created_at,
    )


@router.get("/users", response_model=Page)
def list_users(
    keyword: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _: User = Depends(require_permission("user.view")),
    db: Session = Depends(get_db),
):
    rows, total = user_service.list_users(db, keyword=keyword, page=page, page_size=page_size)
    return Page(items=[_to_item(u) for u in rows], total=total, page=page, page_size=page_size)


@router.post("/users", response_model=UserItem, status_code=201)
def create_user(
    body: UserCreate,
    user: User = Depends(require_permission("user.create")),
    db: Session = Depends(get_db),
):
    return _to_item(
        user_service.create_user(
            db, username=body.username, display_name=body.display_name,
            password=body.password, role_ids=body.role_ids, actor=user,
        )
    )


@router.get("/users/{user_id}", response_model=UserItem)
def get_user(
    user_id: int,
    _: User = Depends(require_permission("user.view")),
    db: Session = Depends(get_db),
):
    return _to_item(user_service.get_user(db, user_id))


@router.put("/users/{user_id}", response_model=UserItem)
def update_user(
    user_id: int,
    body: UserUpdate,
    user: User = Depends(require_permission("user.edit")),
    db: Session = Depends(get_db),
):
    return _to_item(
        user_service.update_user(
            db, user_service.get_user(db, user_id),
            display_name=body.display_name, status=body.status, role_ids=body.role_ids, actor=user,
        )
    )


@router.patch("/users/{user_id}/status", response_model=UserItem)
def set_user_status(
    user_id: int,
    body: UserStatusUpdate,
    user: User = Depends(require_permission("user.disable")),
    db: Session = Depends(get_db),
):
    return _to_item(
        user_service.set_user_status(db, user_service.get_user(db, user_id), status=body.status, actor=user)
    )


@router.post("/users/{user_id}/reset-password", response_model=ResetPasswordResponse)
def reset_password(
    user_id: int,
    body: ResetPasswordRequest,
    user: User = Depends(require_permission("user.edit")),
    db: Session = Depends(get_db),
):
    temp = user_service.reset_password(
        db, user_service.get_user(db, user_id), new_password=body.new_password, actor=user
    )
    return ResetPasswordResponse(temporary_password=temp)
