"""Consultation endpoints (US2/US4/US5): consultations, messages, status, ratings."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.core.db import get_db
from app.core.permissions import get_user_permissions, require_permission
from app.models.consultation import Consultation
from app.models.doctor import Doctor
from app.models.user import User
from app.schemas import (
    ConsultationCreate,
    ConsultationDetail,
    ConsultationItem,
    ConsultationStatusUpdate,
    MessageCreate,
    Page,
    RatingCreate,
    ReadResult,
    VideoRoomIn,
)
from app.services import consultation_service

router = APIRouter(tags=["consultations"])


def _consultation_item(c: Consultation, db: Session) -> ConsultationItem:
    return ConsultationItem(
        id=c.id,
        type=c.type,
        patient_name=c.patient.name if c.patient else None,
        doctor_id=c.doctor_id,
        doctor_name=c.doctor.name if c.doctor else None,
        status=c.status,
        appointment_at=c.appointment_at,
        unread_count=consultation_service.unread_count_for(db, c, "doctor"),
        created_at=c.created_at,
    )


def _consultation_detail(c: Consultation) -> ConsultationDetail:
    rating = None
    if c.rating is not None:
        rating = {
            "id": c.rating.id,
            "consultation_id": c.id,
            "patient_name": c.rating.patient.name if c.rating.patient else None,
            "doctor_name": c.doctor.name if c.doctor else None,
            "score": c.rating.score,
            "comment": c.rating.comment,
            "created_at": c.rating.created_at.isoformat(),
        }
    return ConsultationDetail(
        id=c.id,
        type=c.type,
        patient={
            "id": c.patient.id,
            "name": c.patient.name,
            "gender": c.patient.gender,
            "phone": c.patient.phone,
        } if c.patient else None,
        doctor_id=c.doctor_id,
        doctor_name=c.doctor.name if c.doctor else None,
        status=c.status,
        appointment_at=c.appointment_at,
        started_at=c.started_at,
        ended_at=c.ended_at,
        messages=[
            {
                "id": m.id, "sender": m.sender, "content_type": m.content_type,
                "content": m.content, "is_read": m.is_read, "sent_at": m.sent_at.isoformat(),
            }
            for m in c.messages
        ],
        rating=rating,
    )


def _linked_doctor_id(db: Session, user: User) -> int | None:
    doctor = db.execute(select(Doctor).where(Doctor.account_id == user.id)).scalar_one_or_none()
    return doctor.id if doctor else None


def _can_access(db: Session, user: User, c: Consultation) -> bool:
    if "consultation.view" in get_user_permissions(db, user):
        return True
    doctor_id = _linked_doctor_id(db, user)
    return doctor_id is not None and doctor_id == c.doctor_id


@router.get("/consultations", response_model=Page)
def list_consultations(
    type: str | None = Query(default=None),
    status: str | None = Query(default=None),
    doctor_id: int | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _: User = Depends(require_permission("consultation.view")),
    db: Session = Depends(get_db),
):
    rows, total = consultation_service.list_consultations(
        db, type=type, status=status, doctor_id=doctor_id, page=page, page_size=page_size
    )
    return Page(items=[_consultation_item(c, db) for c in rows], total=total, page=page, page_size=page_size)


@router.post("/consultations", response_model=ConsultationDetail, status_code=201)
def create_consultation(
    body: ConsultationCreate,
    user: User = Depends(require_permission("consultation.create")),
    db: Session = Depends(get_db),
):
    c = consultation_service.create_consultation(
        db, type=body.type, patient_id=body.patient_id, doctor_id=body.doctor_id,
        appointment_at=body.appointment_at, appointment_duration=body.appointment_duration,
        actor=user,
    )
    return _consultation_detail(c)


@router.get("/consultations/{consultation_id}", response_model=ConsultationDetail)
def get_consultation(
    consultation_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    c = consultation_service.get_consultation(db, consultation_id)
    if not _can_access(db, user, c):
        raise HTTPException(status_code=403, detail="无权限查看该问诊")
    return _consultation_detail(c)


@router.post("/consultations/{consultation_id}/messages", response_model=ConsultationDetail)
def add_message(
    consultation_id: int,
    body: MessageCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    c = consultation_service.get_consultation(db, consultation_id)
    if not _can_access(db, user, c):
        raise HTTPException(status_code=403, detail="无权限操作该问诊")
    consultation_service.add_message(db, c, sender=body.sender, content_type=body.content_type, content=body.content)
    db.refresh(c)
    return _consultation_detail(c)


@router.post("/consultations/{consultation_id}/read", response_model=ReadResult)
def mark_read(
    consultation_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    c = consultation_service.get_consultation(db, consultation_id)
    if not _can_access(db, user, c):
        raise HTTPException(status_code=403, detail="无权限操作该问诊")
    marked = consultation_service.mark_read(db, c, for_sender="doctor")
    return ReadResult(marked=marked)


@router.patch("/consultations/{consultation_id}/status", response_model=ConsultationDetail)
def set_status(
    consultation_id: int,
    body: ConsultationStatusUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    c = consultation_service.get_consultation(db, consultation_id)
    if not _can_access(db, user, c):
        raise HTTPException(status_code=403, detail="无权限操作该问诊")
    c = consultation_service.set_consultation_status(db, c, status=body.status, actor=user)
    return _consultation_detail(c)


@router.post("/consultations/{consultation_id}/rating", response_model=ConsultationDetail, status_code=201)
def create_rating(
    consultation_id: int,
    body: RatingCreate,
    user: User = Depends(require_permission("consultation.create")),
    db: Session = Depends(get_db),
):
    c = consultation_service.get_consultation(db, consultation_id)
    consultation_service.create_rating(
        db, c, patient_id=c.patient_id, score=body.score, comment=body.comment, actor=user
    )
    db.refresh(c)
    return _consultation_detail(c)


@router.post("/consultations/{consultation_id}/video-room", response_model=ConsultationDetail)
def set_video_room(
    consultation_id: int,
    body: VideoRoomIn,
    user: User = Depends(require_permission("consultation.edit")),
    db: Session = Depends(get_db),
):
    c = consultation_service.get_consultation(db, consultation_id)
    c = consultation_service.set_video_room(db, c, trtc_room_id=body.trtc_room_id)
    return _consultation_detail(c)


@router.get("/ratings", response_model=Page)
def list_ratings(
    doctor_id: int | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _: User = Depends(require_permission("consultation.view")),
    db: Session = Depends(get_db),
):
    rows, total = consultation_service.list_ratings(db, doctor_id=doctor_id, page=page, page_size=page_size)
    items = [
        {
            "id": r.id,
            "consultation_id": r.consultation_id,
            "patient_name": r.consultation.patient.name if r.consultation.patient else None,
            "doctor_name": r.consultation.doctor.name if r.consultation.doctor else None,
            "score": r.score,
            "comment": r.comment,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]
    return Page(items=items, total=total, page=page, page_size=page_size)
