"""Schedule template day (模板日: 星期 × 起止时间 × 多名医生)."""
from datetime import time

from sqlalchemy import ForeignKey, Integer, Time, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class ScheduleTemplateDay(Base):
    __tablename__ = "schedule_template_day"
    __table_args__ = (
        UniqueConstraint("template_id", "weekday", "start_time", "end_time", name="uq_tpl_day_slot"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    template_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("schedule_template.id"), nullable=False
    )
    weekday: Mapped[int] = mapped_column(Integer, nullable=False)  # 1=Mon .. 7=Sun
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)

    template = relationship("ScheduleTemplate", back_populates="days")
    doctors = relationship(
        "ScheduleTemplateDayDoctor", back_populates="template_day",
        cascade="all, delete-orphan", lazy="selectin",
    )


class ScheduleTemplateDayDoctor(Base):
    __tablename__ = "schedule_template_day_doctor"
    __table_args__ = (
        UniqueConstraint("template_day_id", "doctor_id", name="uq_tpl_day_doctor"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    template_day_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("schedule_template_day.id"), nullable=False
    )
    doctor_id: Mapped[int] = mapped_column(Integer, ForeignKey("doctor.id"), nullable=False)

    template_day = relationship("ScheduleTemplateDay", back_populates="doctors")
    doctor = relationship("Doctor", lazy="selectin")
