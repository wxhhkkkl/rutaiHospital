"""Audit log query endpoints (contracts §审计). Read-only, requires audit.view (FR-018)."""
from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.pagination import paginate
from app.core.permissions import require_permission
from app.models.audit import AuditLog
from app.models.user import User
from app.schemas import AuditItem, Page

router = APIRouter(tags=["audit"])


@router.get("/audit-logs", response_model=Page)
def list_audit_logs(
    module: str | None = Query(default=None),
    actor_id: int | None = Query(default=None),
    start_time: datetime | None = Query(default=None),
    end_time: datetime | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _: User = Depends(require_permission("audit.view")),
    db: Session = Depends(get_db),
):
    stmt = select(AuditLog).order_by(AuditLog.id.desc())
    if module:
        stmt = stmt.where(AuditLog.module == module)
    if actor_id is not None:
        stmt = stmt.where(AuditLog.actor_id == actor_id)
    if start_time:
        stmt = stmt.where(AuditLog.created_at >= start_time)
    if end_time:
        stmt = stmt.where(AuditLog.created_at <= end_time)
    rows, total = paginate(db, stmt, page, page_size)
    return Page(items=[AuditItem.model_validate(a) for a in rows], total=total, page=page, page_size=page_size)
