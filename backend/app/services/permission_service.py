"""Permission registry (US1). Reads the seeded permission table."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.permission import Permission


def list_permissions(db: Session) -> dict[str, list[str]]:
    """Group permission actions by module, e.g. {"patient": ["view", ...]}."""
    rows = db.execute(select(Permission).order_by(Permission.module, Permission.action)).scalars()
    groups: dict[str, list[str]] = {}
    for p in rows:
        groups.setdefault(p.module, []).append(p.action)
    return groups
