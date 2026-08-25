"""Auth endpoints (contracts §认证): login / me / change-password."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.auth import create_access_token, get_current_user_lax
from app.core.config import settings
from app.core.db import get_db
from app.core.permissions import get_user_permissions
from app.core.security import (
    check_password_policy,
    hash_password,
    lockout_deadline,
    utcnow,
    verify_password,
)
from app.models.user import User
from app.schemas import (
    ChangePasswordRequest,
    LoginRequest,
    LoginResponse,
    MeResponse,
    UserBrief,
)

router = APIRouter(prefix="/auth", tags=["auth"])


def _is_locked(user: User) -> bool:
    return user.locked_until is not None and user.locked_until > utcnow()


@router.post("/login", response_model=LoginResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == body.username).first()
    if user is None:
        raise HTTPException(status_code=401, detail="用户名不存在")
    if user.status != "enabled":
        raise HTTPException(status_code=403, detail="账户已停用")
    if _is_locked(user):
        raise HTTPException(status_code=403, detail="账户已锁定，请稍后再试")

    if not verify_password(body.password, user.password_hash):
        user.failed_login_count += 1
        if user.failed_login_count >= settings.max_login_attempts:
            user.locked_until = lockout_deadline()  # FR-015 lock on 5th failure
            user.failed_login_count = 0
        db.commit()
        raise HTTPException(status_code=400, detail="密码错误")

    user.failed_login_count = 0
    user.locked_until = None
    user.last_login_at = utcnow()
    db.commit()
    db.refresh(user)

    perms = get_user_permissions(db, user)
    return LoginResponse(
        access_token=create_access_token(user.id, user.username),
        expires_in=settings.token_expire_minutes * 60,
        user=UserBrief.model_validate(user),
        permissions=sorted(perms),
        must_change_password=user.must_change_password,
    )


@router.get("/me", response_model=MeResponse)
def me(user: User = Depends(get_current_user_lax), db: Session = Depends(get_db)):
    return MeResponse(
        id=user.id,
        username=user.username,
        display_name=user.display_name,
        permissions=sorted(get_user_permissions(db, user)),
        must_change_password=user.must_change_password,
    )


@router.post("/change-password", status_code=204)
def change_password(
    body: ChangePasswordRequest,
    user: User = Depends(get_current_user_lax),
    db: Session = Depends(get_db),
):
    if not verify_password(body.old_password, user.password_hash):
        raise HTTPException(status_code=400, detail="原密码错误")
    ok, msg = check_password_policy(body.new_password)
    if not ok:
        raise HTTPException(status_code=400, detail=msg)
    user.password_hash = hash_password(body.new_password)
    user.must_change_password = False  # FR-016
    db.commit()
