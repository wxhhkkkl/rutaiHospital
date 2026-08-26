"""Consultation management (US2/US4/US5): create, status flow, messages, read, ratings."""
from datetime import datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.pagination import paginate
from app.core.security import utcnow
from app.models.consultation import Consultation
from app.models.consultation_message import ConsultationMessage
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.rating import Rating
from app.models.user import User
from app.services import audit_service

VALID_TRANSITIONS = {"pending": {"ongoing"}, "ongoing": {"finished"}}


def _ensure_online_doctor(db: Session, doctor_id: int) -> None:
    doctor = db.get(Doctor, doctor_id)
    if doctor is None or not doctor.can_online:
        raise HTTPException(status_code=422, detail="医生不可在线问诊")


def _ensure_patient(db: Session, patient_id: int) -> None:
    if db.get(Patient, patient_id) is None:
        raise HTTPException(status_code=422, detail="患者不存在")


# ---------- Consultations ----------

def create_consultation(
    db: Session,
    *,
    type: str,
    patient_id: int,
    doctor_id: int,
    appointment_at: datetime | None = None,
    appointment_duration: int = 30,
    actor: User | None = None,
) -> Consultation:
    if type not in {"text", "video", "phone"}:
        raise HTTPException(status_code=422, detail="非法问诊类型")
    _ensure_online_doctor(db, doctor_id)
    _ensure_patient(db, patient_id)
    if type == "phone":
        if appointment_at is None:
            raise HTTPException(status_code=422, detail="电话预约需指定时间段")
        _check_phone_conflict(db, doctor_id, appointment_at, appointment_duration, exclude_id=None)
    consultation = Consultation(
        type=type, patient_id=patient_id, doctor_id=doctor_id, status="pending",
        appointment_at=appointment_at if type == "phone" else None,
        appointment_duration=appointment_duration,
    )
    db.add(consultation)
    db.flush()
    audit_service.write_audit(
        db, actor=actor, module="consultation", action="create", target_type="consultation",
        target_id=consultation.id,
        changes={"after": {"type": type, "doctor_id": doctor_id, "patient_id": patient_id}},
    )
    db.commit()
    db.refresh(consultation)
    return consultation


def get_consultation(db: Session, consultation_id: int) -> Consultation:
    c = db.get(Consultation, consultation_id)
    if c is None:
        raise HTTPException(status_code=404, detail="问诊不存在")
    return c


def list_consultations(
    db: Session, *, type: str | None = None, status: str | None = None,
    doctor_id: int | None = None, page: int = 1, page_size: int = 20,
):
    stmt = select(Consultation)
    if type:
        stmt = stmt.where(Consultation.type == type)
    if status:
        stmt = stmt.where(Consultation.status == status)
    if doctor_id is not None:
        stmt = stmt.where(Consultation.doctor_id == doctor_id)
    stmt = stmt.order_by(Consultation.id.desc())
    return paginate(db, stmt, page, page_size)


def set_consultation_status(
    db: Session, consultation: Consultation, *, status: str, actor: User
) -> Consultation:
    if status not in {"pending", "ongoing", "finished"}:
        raise HTTPException(status_code=422, detail="非法状态")
    if consultation.status == status:
        return consultation
    if status not in VALID_TRANSITIONS.get(consultation.status, set()):
        raise HTTPException(status_code=409, detail="非法状态流转")
    consultation.status = status
    if status == "ongoing":
        consultation.started_at = utcnow()
    if status == "finished":
        consultation.ended_at = utcnow()
    audit_service.write_audit(
        db, actor=actor, module="consultation", action="status", target_type="consultation",
        target_id=consultation.id, changes={"after": {"status": status}},
    )
    db.commit()
    db.refresh(consultation)
    return consultation


def set_video_room(db: Session, consultation: Consultation, *, trtc_room_id: str) -> Consultation:
    """预留：小程序端视频会话创建后回填 trtc_room_id（FR-010）。"""
    consultation.trtc_room_id = trtc_room_id
    db.commit()
    db.refresh(consultation)
    return consultation


def _check_phone_conflict(
    db: Session, doctor_id: int, start: datetime, duration: int, exclude_id: int | None
) -> None:
    day_start = start.replace(hour=0, minute=0, second=0, microsecond=0)
    day_end = start.replace(hour=23, minute=59, second=59, microsecond=999999)
    stmt = select(Consultation).where(
        Consultation.doctor_id == doctor_id,
        Consultation.type == "phone",
        Consultation.appointment_at >= day_start,
        Consultation.appointment_at <= day_end,
    )
    if exclude_id is not None:
        stmt = stmt.where(Consultation.id != exclude_id)
    end = start + timedelta(minutes=duration)
    for c in db.execute(stmt).scalars().all():
        c_end = c.appointment_at + timedelta(minutes=c.appointment_duration)
        if start < c_end and c.appointment_at < end:
            raise HTTPException(status_code=409, detail="该时段与医生其他电话预约冲突")


# ---------- Messages ----------

def add_message(
    db: Session, consultation: Consultation, *,
    sender: str, content_type: str, content: str,
) -> ConsultationMessage:
    if sender not in {"patient", "doctor"}:
        raise HTTPException(status_code=422, detail="非法发送方")
    if content_type not in {"text", "image"}:
        raise HTTPException(status_code=422, detail="非法内容类型")
    msg = ConsultationMessage(
        consultation_id=consultation.id, sender=sender,
        content_type=content_type, content=content,
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)
    return msg


def mark_read(db: Session, consultation: Consultation, *, for_sender: str) -> int:
    unread = db.execute(
        select(ConsultationMessage).where(
            ConsultationMessage.consultation_id == consultation.id,
            ConsultationMessage.sender != for_sender,
            ConsultationMessage.is_read.is_(False),
        )
    ).scalars().all()
    now = utcnow()
    for m in unread:
        m.is_read = True
        m.read_at = now
    db.commit()
    return len(unread)


def unread_count_for(db: Session, consultation: Consultation, for_sender: str) -> int:
    return db.execute(
        select(func.count()).select_from(ConsultationMessage).where(
            ConsultationMessage.consultation_id == consultation.id,
            ConsultationMessage.sender != for_sender,
            ConsultationMessage.is_read.is_(False),
        )
    ).scalar() or 0


# ---------- Ratings (US5) ----------

def create_rating(
    db: Session, consultation: Consultation, *,
    patient_id: int, score: int, comment: str | None, actor: User | None = None,
) -> Rating:
    if consultation.status != "finished":
        raise HTTPException(status_code=409, detail="问诊尚未完成，不能评分")
    if consultation.rating is not None:
        raise HTTPException(status_code=409, detail="该问诊已评分")
    if not (1 <= score <= 5):
        raise HTTPException(status_code=422, detail="评分须为 1-5")
    rating = Rating(
        consultation_id=consultation.id, patient_id=patient_id, score=score, comment=comment,
    )
    db.add(rating)
    db.commit()
    db.refresh(rating)
    return rating


def list_ratings(db: Session, *, doctor_id: int | None = None, page: int = 1, page_size: int = 20):
    stmt = select(Rating).join(Consultation, Consultation.id == Rating.consultation_id)
    if doctor_id is not None:
        stmt = stmt.where(Consultation.doctor_id == doctor_id)
    stmt = stmt.order_by(Rating.id.desc())
    return paginate(db, stmt, page, page_size)
