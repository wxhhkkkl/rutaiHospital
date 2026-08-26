"""Doctor workbench (US3): aggregate own schedule + tasks + unread counts."""
from datetime import date, timedelta

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.doctor import Doctor
from app.models.schedule import Schedule, ScheduleDoctor
from app.models.consultation import Consultation
from app.models.user import User
from app.services import consultation_service, schedule_service


def get_doctor_for_user(db: Session, user: User) -> Doctor:
    """Current user's linked doctor record (via doctor.account_id)."""
    doctor = db.execute(
        select(Doctor).where(Doctor.account_id == user.id)
    ).scalar_one_or_none()
    if doctor is None:
        raise HTTPException(status_code=403, detail="当前账户未关联医生档案，无法访问工作台")
    return doctor


def overview(db: Session, user: User) -> dict:
    doctor = get_doctor_for_user(db, user)
    today = date.today()
    tomorrow = today + timedelta(days=1)

    today_rows = db.execute(
        select(Schedule)
        .join(ScheduleDoctor, ScheduleDoctor.schedule_id == Schedule.id)
        .where(
            ScheduleDoctor.doctor_id == doctor.id, Schedule.date == today,
            Schedule.status == "enabled",
        )
        .order_by(Schedule.start_time)
    ).scalars().all()
    upcoming_rows = db.execute(
        select(Schedule)
        .join(ScheduleDoctor, ScheduleDoctor.schedule_id == Schedule.id)
        .where(
            ScheduleDoctor.doctor_id == doctor.id, Schedule.date >= tomorrow,
            Schedule.status == "enabled",
        )
        .order_by(Schedule.date, Schedule.start_time)
        .limit(14)
    ).scalars().all()
    active = db.execute(
        select(Consultation)
        .where(Consultation.doctor_id == doctor.id, Consultation.status.in_(["pending", "ongoing"]))
        .order_by(Consultation.created_at)
    ).scalars().all()

    phone_today = [
        c for c in active
        if c.type == "phone" and c.appointment_at and c.appointment_at.date() == today
    ]
    total_unread = sum(
        consultation_service.unread_count_for(db, c, "doctor") for c in active
    )

    return {
        "today_schedule": [
            {"date": s.date.isoformat(), "start_time": schedule_service.fmt_time(s.start_time),
             "end_time": schedule_service.fmt_time(s.end_time)}
            for s in today_rows
        ],
        "upcoming_schedule": [
            {"date": s.date.isoformat(), "start_time": schedule_service.fmt_time(s.start_time),
             "end_time": schedule_service.fmt_time(s.end_time)}
            for s in upcoming_rows
        ],
        "pending_consultations": [
            {
                "id": c.id,
                "type": c.type,
                "patient_name": c.patient.name,
                "unread_count": consultation_service.unread_count_for(db, c, "doctor"),
                "created_at": c.created_at.isoformat(),
            }
            for c in active
        ],
        "phone_appointments_today": [
            {
                "id": c.id,
                "appointment_at": c.appointment_at.isoformat() if c.appointment_at else None,
                "patient_name": c.patient.name,
            }
            for c in phone_today
        ],
        "total_unread": total_unread,
    }


def list_my_consultations(
    db: Session, user: User, *, status: str | None = None, page: int = 1, page_size: int = 20,
):
    doctor = get_doctor_for_user(db, user)
    return consultation_service.list_consultations(
        db, status=status, doctor_id=doctor.id, page=page, page_size=page_size
    )
