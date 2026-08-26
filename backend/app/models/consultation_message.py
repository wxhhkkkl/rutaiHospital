"""Consultation message (图文问诊消息, 含已读/未读)."""
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.core.security import utcnow


class ConsultationMessage(Base):
    __tablename__ = "consultation_message"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    consultation_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("consultation.id"), nullable=False
    )
    sender: Mapped[str] = mapped_column(String(16), nullable=False)  # patient/doctor
    content_type: Mapped[str] = mapped_column(String(16), nullable=False)  # text/image
    content: Mapped[str] = mapped_column(Text, nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    read_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    sent_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    consultation = relationship("Consultation", back_populates="messages")
