"""Department endpoints (科室管理)."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.permissions import require_permission
from app.models.user import User
from app.schemas import (
    DepartmentCreate,
    DepartmentItem,
    DepartmentStatusUpdate,
    DepartmentUpdate,
    Page,
)
from app.services import department_service

router = APIRouter(tags=["departments"])


@router.get("/departments", response_model=Page)
def list_departments(
    keyword: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _: User = Depends(require_permission("department.view")),
    db: Session = Depends(get_db),
):
    rows, total = department_service.list_departments(
        db, keyword=keyword, page=page, page_size=page_size
    )
    return Page(
        items=[DepartmentItem.model_validate(d) for d in rows],
        total=total, page=page, page_size=page_size,
    )


@router.post("/departments", response_model=DepartmentItem, status_code=201)
def create_department(
    body: DepartmentCreate,
    user: User = Depends(require_permission("department.create")),
    db: Session = Depends(get_db),
):
    return DepartmentItem.model_validate(
        department_service.create_department(db, name=body.name, his_id=body.his_id, actor=user)
    )


@router.get("/departments/{department_id}", response_model=DepartmentItem)
def get_department(
    department_id: int,
    _: User = Depends(require_permission("department.view")),
    db: Session = Depends(get_db),
):
    return DepartmentItem.model_validate(department_service.get_department(db, department_id))


@router.put("/departments/{department_id}", response_model=DepartmentItem)
def update_department(
    department_id: int,
    body: DepartmentUpdate,
    user: User = Depends(require_permission("department.edit")),
    db: Session = Depends(get_db),
):
    return DepartmentItem.model_validate(
        department_service.update_department(
            db, department_service.get_department(db, department_id),
            name=body.name, his_id=body.his_id, actor=user,
        )
    )


@router.patch("/departments/{department_id}/status", response_model=DepartmentItem)
def set_department_status(
    department_id: int,
    body: DepartmentStatusUpdate,
    user: User = Depends(require_permission("department.disable")),
    db: Session = Depends(get_db),
):
    return DepartmentItem.model_validate(
        department_service.set_department_status(
            db, department_service.get_department(db, department_id), status=body.status, actor=user
        )
    )
