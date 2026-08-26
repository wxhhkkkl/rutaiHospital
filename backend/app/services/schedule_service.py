"""Schedule management (US1): template CRUD, apply/overwrite, slot CRUD."""
from datetime import date, time, timedelta

from fastapi import HTTPException
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.pagination import paginate
from app.models.doctor import Doctor
from app.models.schedule import Schedule, ScheduleDoctor
from app.models.schedule_template import ScheduleTemplate
from app.models.schedule_template_day import ScheduleTemplateDay, ScheduleTemplateDayDoctor
from app.models.user import User
from app.services import audit_service


def fmt_time(t: time) -> str:
    return t.strftime("%H:%M")


def _overlaps(s1: time, e1: time, s2: time, e2: time) -> bool:
    """Half-open [start, end): adjacent slots do not conflict."""
    return s1 < e2 and s2 < e1


def _ensure_doctors_online(db: Session, doctor_ids: set[int]) -> None:
    if not doctor_ids:
        return
    found = {d.id: d for d in db.execute(select(Doctor).where(Doctor.id.in_(doctor_ids))).scalars().all()}
    for did in doctor_ids:
        doctor = found.get(did)
        if doctor is None or not doctor.can_online:
            raise HTTPException(status_code=422, detail="医生不存在或未开启可在线问诊")


def _validate_days(days: list[dict]) -> None:
    seen: set[tuple[int, time]] = set()
    for d in days:
        if d["weekday"] not in range(1, 8):
            raise HTTPException(status_code=422, detail="星期须为 1-7")
        if d["start_time"] >= d["end_time"]:
            raise HTTPException(status_code=422, detail="时段结束时间须晚于开始时间")
        key = (d["weekday"], d["start_time"], d["end_time"])
        if key in seen:
            raise HTTPException(status_code=409, detail="模板内同一星期同一时段重复安排（排班冲突）")
        seen.add(key)

    by_weekday: dict[int, list[dict]] = {}
    for d in days:
        by_weekday.setdefault(d["weekday"], []).append(d)
    for wdays in by_weekday.values():
        for i in range(len(wdays)):
            for j in range(i + 1, len(wdays)):
                a, b = wdays[i], wdays[j]
                shared = set(a["doctor_ids"]) & set(b["doctor_ids"])
                if shared and _overlaps(a["start_time"], a["end_time"], b["start_time"], b["end_time"]):
                    raise HTTPException(
                        status_code=409,
                        detail="模板内同一医生同一星期重叠时段重复安排（排班冲突）",
                    )


# ---------- Templates ----------

def list_templates(db: Session, *, keyword: str | None = None, page: int = 1, page_size: int = 20):
    stmt = select(ScheduleTemplate)
    if keyword:
        stmt = stmt.where(ScheduleTemplate.name.like(f"%{keyword}%"))
    stmt = stmt.order_by(ScheduleTemplate.id)
    return paginate(db, stmt, page, page_size)


def get_template(db: Session, template_id: int) -> ScheduleTemplate:
    tpl = db.get(ScheduleTemplate, template_id)
    if tpl is None:
        raise HTTPException(status_code=404, detail="模板不存在")
    return tpl


def _build_days(tpl: ScheduleTemplate, days: list[dict]) -> None:
    for d in days:
        day = ScheduleTemplateDay(
            weekday=d["weekday"], start_time=d["start_time"], end_time=d["end_time"]
        )
        for did in set(d["doctor_ids"]):
            day.doctors.append(ScheduleTemplateDayDoctor(doctor_id=did))
        tpl.days.append(day)


def create_template(db: Session, *, name: str, days: list[dict], actor: User) -> ScheduleTemplate:
    if db.execute(select(ScheduleTemplate.id).where(ScheduleTemplate.name == name)).first():
        raise HTTPException(status_code=409, detail="模板名称已存在")
    _validate_days(days)
    _ensure_doctors_online(db, {did for d in days for did in d["doctor_ids"]})
    tpl = ScheduleTemplate(name=name, status="enabled")
    _build_days(tpl, days)
    db.add(tpl)
    db.flush()
    audit_service.write_audit(
        db, actor=actor, module="schedule", action="create", target_type="schedule_template",
        target_id=tpl.id, changes={"after": {"name": name, "days": len(days)}},
    )
    db.commit()
    db.refresh(tpl)
    return tpl


def update_template(
    db: Session, tpl: ScheduleTemplate, *, name: str, days: list[dict], actor: User
) -> ScheduleTemplate:
    dup = db.execute(
        select(ScheduleTemplate.id).where(
            ScheduleTemplate.id != tpl.id, ScheduleTemplate.name == name
        )
    ).first()
    if dup:
        raise HTTPException(status_code=409, detail="模板名称已存在")
    _validate_days(days)
    _ensure_doctors_online(db, {did for d in days for did in d["doctor_ids"]})
    tpl.name = name
    tpl.days.clear()
    _build_days(tpl, days)
    audit_service.write_audit(
        db, actor=actor, module="schedule", action="edit", target_type="schedule_template",
        target_id=tpl.id, changes={"after": {"name": name, "days": len(days)}},
    )
    db.commit()
    db.refresh(tpl)
    return tpl


def set_template_status(db: Session, tpl: ScheduleTemplate, *, status: str, actor: User) -> ScheduleTemplate:
    tpl.status = status
    audit_service.write_audit(
        db, actor=actor, module="schedule",
        action="disable" if status == "disabled" else "enable",
        target_type="schedule_template", target_id=tpl.id,
        changes={"after": {"status": status}},
    )
    db.commit()
    db.refresh(tpl)
    return tpl


def apply_template(
    db: Session, tpl: ScheduleTemplate, *, start_date: date, end_date: date,
    overwrite: bool, actor: User,
) -> tuple[int, int]:
    """Apply template to a date range. overwrite=True clears the range first."""
    if tpl.status != "enabled":
        raise HTTPException(status_code=400, detail="模板已停用，不可应用")
    if end_date < start_date:
        raise HTTPException(status_code=422, detail="日期范围无效")
    if overwrite:
        in_range = select(Schedule.id).where(Schedule.date >= start_date, Schedule.date <= end_date)
        db.execute(delete(ScheduleDoctor).where(ScheduleDoctor.schedule_id.in_(in_range)))
        db.execute(delete(Schedule).where(Schedule.date >= start_date, Schedule.date <= end_date))
        db.flush()

    existing: dict[date, list[tuple[time, time, set[int]]]] = {}
    if not overwrite:
        for s in db.execute(
            select(Schedule).where(Schedule.date >= start_date, Schedule.date <= end_date)
        ).scalars().all():
            existing.setdefault(s.date, []).append(
                (s.start_time, s.end_time, {sd.doctor_id for sd in s.doctors})
            )

    generated, conflicts = 0, 0
    d = start_date
    while d <= end_date:
        for day in tpl.days:
            if day.weekday != d.isoweekday():
                continue
            doctors = {sd.doctor_id for sd in day.doctors}
            if not overwrite:
                day_slots = existing.get(d, [])
                slot_conflict = any(st == day.start_time and et == day.end_time for (st, et, _ds) in day_slots)
                doc_conflict = any(
                    _overlaps(day.start_time, day.end_time, st, et) and (doctors & ds)
                    for (st, et, ds) in day_slots
                )
                if slot_conflict or doc_conflict:
                    conflicts += 1
                    continue
            slot = Schedule(
                date=d, start_time=day.start_time, end_time=day.end_time,
                source_template_id=tpl.id, status="enabled",
            )
            db.add(slot)
            db.flush()
            for did in doctors:
                db.add(ScheduleDoctor(schedule_id=slot.id, doctor_id=did))
            generated += 1
        d += timedelta(days=1)
    audit_service.write_audit(
        db, actor=actor, module="schedule", action="apply", target_type="schedule_template",
        target_id=tpl.id,
        changes={"after": {"start_date": start_date.isoformat(), "end_date": end_date.isoformat()}},
    )
    db.commit()
    return generated, conflicts


# ---------- Calendar / slot management ----------

def list_schedules(db: Session, *, start_date: date, end_date: date):
    rows = db.execute(
        select(Schedule)
        .where(Schedule.date >= start_date, Schedule.date <= end_date)
        .order_by(Schedule.date, Schedule.start_time)
    ).scalars().all()
    return list(rows)


def get_slot(db: Session, slot_id: int) -> Schedule:
    slot = db.get(Schedule, slot_id)
    if slot is None:
        raise HTTPException(status_code=404, detail="排班时段不存在")
    return slot


def _slot_exists(
    db: Session, *, date: date, start_time: time, end_time: time,
    exclude_slot_id: int | None = None,
) -> bool:
    stmt = select(Schedule.id).where(
        Schedule.date == date, Schedule.start_time == start_time, Schedule.end_time == end_time
    )
    if exclude_slot_id is not None:
        stmt = stmt.where(Schedule.id != exclude_slot_id)
    return db.execute(stmt).first() is not None


def _doctor_overlap_ids(
    db: Session, *, date: date, start_time: time, end_time: time,
    exclude_slot_id: int | None = None,
) -> set[int]:
    stmt = (
        select(ScheduleDoctor.doctor_id)
        .join(Schedule, Schedule.id == ScheduleDoctor.schedule_id)
        .where(
            Schedule.date == date,
            Schedule.status == "enabled",
            Schedule.start_time < end_time,
            Schedule.end_time > start_time,
        )
    )
    if exclude_slot_id is not None:
        stmt = stmt.where(Schedule.id != exclude_slot_id)
    return set(db.execute(stmt).scalars().all())


def create_slot(
    db: Session, *, date: date, start_time: time, end_time: time,
    doctor_ids: list[int], actor: User,
) -> Schedule:
    if start_time >= end_time:
        raise HTTPException(status_code=422, detail="时段结束时间须晚于开始时间")
    _ensure_doctors_online(db, set(doctor_ids))
    if _slot_exists(db, date=date, start_time=start_time, end_time=end_time):
        raise HTTPException(
            status_code=409,
            detail=f"该日期 {fmt_time(start_time)}-{fmt_time(end_time)} 时段已存在",
        )
    if _doctor_overlap_ids(db, date=date, start_time=start_time, end_time=end_time) & set(doctor_ids):
        raise HTTPException(status_code=409, detail="医生在该日期的重叠时段已有排班")
    slot = Schedule(date=date, start_time=start_time, end_time=end_time, status="enabled")
    db.add(slot)
    db.flush()
    for did in set(doctor_ids):
        db.add(ScheduleDoctor(schedule_id=slot.id, doctor_id=did))
    audit_service.write_audit(
        db, actor=actor, module="schedule", action="create", target_type="schedule",
        target_id=slot.id,
        changes={"after": {
            "date": date.isoformat(), "start_time": fmt_time(start_time),
            "end_time": fmt_time(end_time), "doctor_ids": sorted(set(doctor_ids)),
        }},
    )
    db.commit()
    db.refresh(slot)
    return slot


def update_slot(
    db: Session, slot: Schedule, *, start_time: time, end_time: time,
    doctor_ids: list[int], actor: User,
) -> Schedule:
    if start_time >= end_time:
        raise HTTPException(status_code=422, detail="时段结束时间须晚于开始时间")
    _ensure_doctors_online(db, set(doctor_ids))
    if _slot_exists(db, date=slot.date, start_time=start_time, end_time=end_time, exclude_slot_id=slot.id):
        raise HTTPException(
            status_code=409,
            detail=f"该日期 {fmt_time(start_time)}-{fmt_time(end_time)} 时段已存在",
        )
    if _doctor_overlap_ids(
        db, date=slot.date, start_time=start_time, end_time=end_time, exclude_slot_id=slot.id
    ) & set(doctor_ids):
        raise HTTPException(status_code=409, detail="医生在该日期的重叠时段已有排班")
    slot.start_time = start_time
    slot.end_time = end_time
    slot.doctors.clear()
    for did in set(doctor_ids):
        slot.doctors.append(ScheduleDoctor(doctor_id=did))
    audit_service.write_audit(
        db, actor=actor, module="schedule", action="edit", target_type="schedule",
        target_id=slot.id,
        changes={"after": {
            "start_time": fmt_time(start_time), "end_time": fmt_time(end_time),
            "doctor_ids": sorted(set(doctor_ids)),
        }},
    )
    db.commit()
    db.refresh(slot)
    return slot


def delete_slot(db: Session, slot: Schedule, actor: User) -> None:
    audit_service.write_audit(
        db, actor=actor, module="schedule", action="disable", target_type="schedule",
        target_id=slot.id, changes={"after": {"status": "deleted"}},
    )
    db.delete(slot)
    db.commit()
