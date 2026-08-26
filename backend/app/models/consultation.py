"""Consultation (问诊: text/video/phone)."""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.core.security import utcnow


class Consultation(Base):
    __tablename__ = "consultation"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    type: Mapped[str] = mapped_column(String(16), nullable=False)  # text/video/phone
    patient_id: Mapped[int] = mapped_column(Integer, ForeignKey("patient.id"), nullable=False)
    doctor_id: Mapped[int] = mapped_column(Integer, ForeignKey("doctor.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="pending", nullable=False)
    appointment_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    appointment_duration: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    trtc_room_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow, onupdate=utcnow, nullable=False
    )

    messages = relationship(
        "ConsultationMessage", back_populates="consultation",
        cascade="all, delete-orphan", lazy="selectin",
        order_by="ConsultationMessage.id",
    )
    rating = relationship("Rating", back_populates="consultation", uselist=False, lazy="selectin")
    patient = relationship("Patient", lazy="selectin")
    doctor = relationship("Doctor", lazy="selectin")
