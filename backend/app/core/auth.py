"""JWT authentication (research §1)."""
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.db import get_db
from app.models.user import User

bearer_scheme = HTTPBearer(auto_error=False)


def create_access_token(user_id: int, username: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.token_expire_minutes)
    payload = {"sub": str(user_id), "username": username, "exp": expire}
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> dict:
    return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])


def get_current_user_lax(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Authenticate only; used by /auth/me and /auth/change-password."""
    if credentials is None:
        raise HTTPException(status_code=401, detail="未认证")
    try:
        payload = decode_token(credentials.credentials)
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(status_code=401, detail="无效或过期的令牌")
    user = db.get(User, user_id)
    if user is None or user.status != "enabled":
        raise HTTPException(status_code=401, detail="账户不可用")
    return user


def get_current_user(user: User = Depends(get_current_user_lax)) -> User:
    """Authenticate AND require initial password to have been changed (FR-016)."""
    if user.must_change_password:
        raise HTTPException(status_code=403, detail="请先修改初始密码后再执行操作")
    return user
