"""Schedule endpoints (US1): templates, apply, calendar, single-day adjust."""
from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.permissions import require_permission
from app.models.user import User
from app.schemas import (
    ApplyResult,
    Page,
    ScheduleItem,
    ScheduleTemplateApply,
    ScheduleTemplateCreate,
    ScheduleTemplateDetail,
    ScheduleTemplateStatusUpdate,
    ScheduleTemplateUpdate,
    SlotUpsert,
)
from app.services import schedule_service

router = APIRouter(tags=["schedules"])


def _template_detail(tpl) -> ScheduleTemplateDetail:
    return ScheduleTemplateDetail(
        id=tpl.id,
        name=tpl.name,
        status=tpl.status,
        days=[
            {
                "weekday": d.weekday,
                "start_time": schedule_service.fmt_time(d.start_time),
                "end_time": schedule_service.fmt_time(d.end_time),
                "doctors": [{"id": sd.doctor_id, "name": sd.doctor.name} for sd in d.doctors],
            }
            for d in tpl.days
        ],
    )


def _schedule_item(s) -> ScheduleItem:
    return ScheduleItem(
        id=s.id,
        date=s.date.isoformat(),
        start_time=schedule_service.fmt_time(s.start_time),
        end_time=schedule_service.fmt_time(s.end_time),
        source_template_id=s.source_template_id,
        status=s.status,
        doctors=[{"id": sd.doctor_id, "name": sd.doctor.name} for sd in s.doctors],
    )


@router.get("/schedule-templates", response_model=Page)
def list_templates(
    keyword: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _: User = Depends(require_permission("schedule.view")),
    db: Session = Depends(get_db),
):
    rows, total = schedule_service.list_templates(db, keyword=keyword, page=page, page_size=page_size)
    items = [
        {"id": t.id, "name": t.name, "status": t.status, "day_count": len(t.days)} for t in rows
    ]
    return Page(items=items, total=total, page=page, page_size=page_size)


@router.post("/schedule-templates", response_model=ScheduleTemplateDetail, status_code=201)
def create_template(
    body: ScheduleTemplateCreate,
    user: User = Depends(require_permission("schedule.create")),
    db: Session = Depends(get_db),
):
    tpl = schedule_service.create_template(
        db, name=body.name, days=[d.model_dump() for d in body.days], actor=user
    )
    return _template_detail(tpl)


@router.get("/schedule-templates/{template_id}", response_model=ScheduleTemplateDetail)
def get_template(
    template_id: int,
    _: User = Depends(require_permission("schedule.view")),
    db: Session = Depends(get_db),
):
    return _template_detail(schedule_service.get_template(db, template_id))


@router.put("/schedule-templates/{template_id}", response_model=ScheduleTemplateDetail)
def update_template(
    template_id: int,
    body: ScheduleTemplateUpdate,
    user: User = Depends(require_permission("schedule.edit")),
    db: Session = Depends(get_db),
):
    tpl = schedule_service.update_template(
        db, schedule_service.get_template(db, template_id),
        name=body.name, days=[d.model_dump() for d in body.days], actor=user,
    )
    return _template_detail(tpl)


@router.patch("/schedule-templates/{template_id}/status", response_model=ScheduleTemplateDetail)
def set_template_status(
    template_id: int,
    body: ScheduleTemplateStatusUpdate,
    user: User = Depends(require_permission("schedule.disable")),
    db: Session = Depends(get_db),
):
    return _template_detail(
        schedule_service.set_template_status(
            db, schedule_service.get_template(db, template_id), status=body.status, actor=user
        )
    )


@router.post("/schedule-templates/{template_id}/apply", response_model=ApplyResult)
def apply_template(
    template_id: int,
    body: ScheduleTemplateApply,
    user: User = Depends(require_permission("schedule.edit")),
    db: Session = Depends(get_db),
):
    generated, conflicts = schedule_service.apply_template(
        db, schedule_service.get_template(db, template_id),
        start_date=body.start_date, end_date=body.end_date, overwrite=body.overwrite, actor=user,
    )
    return ApplyResult(applied_days=generated, conflicts=conflicts)


@router.get("/schedules", response_model=Page)
def list_schedules(
    start_date: date,
    end_date: date,
    _: User = Depends(require_permission("schedule.view")),
    db: Session = Depends(get_db),
):
    rows = schedule_service.list_schedules(db, start_date=start_date, end_date=end_date)
    items = [_schedule_item(s) for s in rows]
    return Page(items=items, total=len(items), page=1, page_size=max(len(items), 1))


@router.post("/schedules/date/{dt}/slots", response_model=ScheduleItem, status_code=201)
def create_slot(
    dt: date,
    body: SlotUpsert,
    user: User = Depends(require_permission("schedule.edit")),
    db: Session = Depends(get_db),
):
    s = schedule_service.create_slot(
        db, date=dt, start_time=body.start_time, end_time=body.end_time,
        doctor_ids=body.doctor_ids, actor=user,
    )
    return _schedule_item(s)


@router.put("/schedules/slots/{slot_id}", response_model=ScheduleItem)
def update_slot(
    slot_id: int,
    body: SlotUpsert,
    user: User = Depends(require_permission("schedule.edit")),
    db: Session = Depends(get_db),
):
    s = schedule_service.update_slot(
        db, schedule_service.get_slot(db, slot_id),
        start_time=body.start_time, end_time=body.end_time,
        doctor_ids=body.doctor_ids, actor=user,
    )
    return _schedule_item(s)


@router.delete("/schedules/slots/{slot_id}", status_code=204)
def delete_slot(
    slot_id: int,
    user: User = Depends(require_permission("schedule.edit")),
    db: Session = Depends(get_db),
):
    schedule_service.delete_slot(db, schedule_service.get_slot(db, slot_id), actor=user)
