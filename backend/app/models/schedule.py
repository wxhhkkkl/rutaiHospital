"""Concrete schedule slot (排班时段: 日期 × 起止时间 × 多名医生)."""
from datetime import date, datetime, time

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, Time, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.core.security import utcnow


class Schedule(Base):
    __tablename__ = "schedule"
    __table_args__ = (
        UniqueConstraint("date", "start_time", "end_time", name="uq_schedule_date_slot"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    date: Mapped[date] = mapped_column(Date, nullable=False)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    source_template_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("schedule_template.id"), nullable=True
    )
    status: Mapped[str] = mapped_column(String(16), default="enabled", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow, onupdate=utcnow, nullable=False
    )

    doctors = relationship(
        "ScheduleDoctor", back_populates="schedule", cascade="all, delete-orphan",
        lazy="selectin",
    )
    source_template = relationship("ScheduleTemplate", lazy="selectin")


class ScheduleDoctor(Base):
    __tablename__ = "schedule_doctor"
    __table_args__ = (
        UniqueConstraint("schedule_id", "doctor_id", name="uq_schedule_doctor"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    schedule_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("schedule.id"), nullable=False
    )
    doctor_id: Mapped[int] = mapped_column(Integer, ForeignKey("doctor.id"), nullable=False)

    schedule = relationship("Schedule", back_populates="doctors")
    doctor = relationship("Doctor", lazy="selectin")
