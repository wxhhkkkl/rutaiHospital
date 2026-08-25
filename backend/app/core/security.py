"""Password hashing and policy enforcement (FR-014/015/016)."""
import re
from datetime import datetime, timedelta, timezone

import bcrypt

from app.core.config import settings


def utcnow() -> datetime:
    """Naive UTC now (DB-friendly)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def check_password_policy(password: str) -> tuple[bool, str]:
    """Return (ok, message). Policy: >=8 chars, letters AND digits (FR-014)."""
    if len(password) < settings.password_min_length:
        return False, f"密码长度至少 {settings.password_min_length} 位"
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return False, "密码必须同时包含字母与数字"
    return True, ""


def lockout_deadline() -> datetime:
    return utcnow() + timedelta(minutes=settings.lockout_minutes)
