"""Doctor endpoints (医生管理)."""
from datetime import date, time

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.permissions import require_permission
from app.models.doctor import Doctor
from app.models.schedule import Schedule, ScheduleDoctor
from app.models.user import User
from app.schemas import DoctorCreate, DoctorItem, DoctorStatusUpdate, DoctorUpdate, Page
from app.services import doctor_service

router = APIRouter(tags=["doctors"])


def _to_item(doctor: Doctor) -> DoctorItem:
    return DoctorItem(
        id=doctor.id,
        name=doctor.name,
        department_id=doctor.department_id,
        department_name=doctor.department.name if doctor.department else None,
        title=doctor.title,
        license_no=doctor.license_no,
        phone=doctor.phone,
        account_id=doctor.account_id,
        his_id=doctor.his_id,
        can_online=doctor.can_online,
        status=doctor.status,
    )


@router.get("/doctors/available")
def list_available_doctors(
    date: date | None = Query(default=None),
    start_time: time | None = Query(default=None),
    end_time: time | None = Query(default=None),
    _: User = Depends(require_permission("consultation.create")),
    db: Session = Depends(get_db),
):
    """可预约的在线医生列表（can_online=true；可按日期+时段过滤在班医生）."""
    stmt = select(Doctor).where(Doctor.status == "enabled", Doctor.can_online.is_(True))
    if date is not None:
        if (start_time is None) != (end_time is None):
            raise HTTPException(status_code=422, detail="指定开始时间时必须同时指定结束时间")
        stmt = (
            stmt.join(ScheduleDoctor, ScheduleDoctor.doctor_id == Doctor.id)
            .join(Schedule, Schedule.id == ScheduleDoctor.schedule_id)
            .where(Schedule.date == date, Schedule.status == "enabled")
            .distinct()
        )
        if start_time is not None and end_time is not None:
            stmt = stmt.where(Schedule.start_time < end_time, Schedule.end_time > start_time)
    rows = db.execute(stmt).scalars().all()
    return [
        {
            "id": d.id,
            "name": d.name,
            "title": d.title,
            "department_name": d.department.name if d.department else None,
        }
        for d in rows
    ]


@router.get("/doctors", response_model=Page)
def list_doctors(
    keyword: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _: User = Depends(require_permission("doctor.view")),
    db: Session = Depends(get_db),
):
    rows, total = doctor_service.list_doctors(db, keyword=keyword, page=page, page_size=page_size)
    return Page(items=[_to_item(d) for d in rows], total=total, page=page, page_size=page_size)


@router.post("/doctors", response_model=DoctorItem, status_code=201)
def create_doctor(
    body: DoctorCreate,
    user: User = Depends(require_permission("doctor.create")),
    db: Session = Depends(get_db),
):
    return _to_item(
        doctor_service.create_doctor(
            db, name=body.name, department_id=body.department_id, title=body.title,
            license_no=body.license_no, phone=body.phone, account_id=body.account_id,
            his_id=body.his_id, can_online=body.can_online, actor=user,
        )
    )


@router.get("/doctors/{doctor_id}", response_model=DoctorItem)
def get_doctor(
    doctor_id: int,
    _: User = Depends(require_permission("doctor.view")),
    db: Session = Depends(get_db),
):
    return _to_item(doctor_service.get_doctor(db, doctor_id))


@router.put("/doctors/{doctor_id}", response_model=DoctorItem)
def update_doctor(
    doctor_id: int,
    body: DoctorUpdate,
    user: User = Depends(require_permission("doctor.edit")),
    db: Session = Depends(get_db),
):
    return _to_item(
        doctor_service.update_doctor(
            db, doctor_service.get_doctor(db, doctor_id),
            name=body.name, department_id=body.department_id, title=body.title,
            license_no=body.license_no, phone=body.phone, account_id=body.account_id,
            his_id=body.his_id, can_online=body.can_online, actor=user,
        )
    )


@router.patch("/doctors/{doctor_id}/status", response_model=DoctorItem)
def set_doctor_status(
    doctor_id: int,
    body: DoctorStatusUpdate,
    user: User = Depends(require_permission("doctor.disable")),
    db: Session = Depends(get_db),
):
    return _to_item(
        doctor_service.set_doctor_status(
            db, doctor_service.get_doctor(db, doctor_id), status=body.status, actor=user
        )
    )
