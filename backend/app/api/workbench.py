"""Doctor workbench endpoints (US3). Data-scoped to the current doctor."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.permissions import require_permission
from app.models.user import User
from app.schemas import Page, WorkbenchOverview
from app.services import workbench_service
from app.api.consultations import _consultation_item

router = APIRouter(tags=["workbench"])


@router.get("/workbench/overview", response_model=WorkbenchOverview)
def overview(
    user: User = Depends(require_permission("workbench.view")),
    db: Session = Depends(get_db),
):
    return workbench_service.overview(db, user)


@router.get("/workbench/consultations", response_model=Page)
def my_consultations(
    status: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(require_permission("workbench.view")),
    db: Session = Depends(get_db),
):
    rows, total = workbench_service.list_my_consultations(
        db, user, status=status, page=page, page_size=page_size
    )
    return Page(items=[_consultation_item(c, db) for c in rows], total=total, page=page, page_size=page_size)
