"""Shared pagination helper."""
from sqlalchemy import func, select
from sqlalchemy.orm import Session


def paginate(db: Session, stmt, page: int, page_size: int):
    """Return (rows, total). page is 1-based; page_size clamped to 100."""
    page = max(page, 1)
    page_size = min(max(page_size, 1), 100)
    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar() or 0
    rows = db.execute(stmt.offset((page - 1) * page_size).limit(page_size)).scalars().all()
    return list(rows), total
