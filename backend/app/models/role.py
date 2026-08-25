"""Role entity (data-model.md §2)."""
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.core.security import utcnow
from app.models.associations import role_permission, user_role


class Role(Base):
    __tablename__ = "sys_role"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_system: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    data_visibility_level: Mapped[str] = mapped_column(
        String(16), default="masked", nullable=False
    )  # 'full' | 'masked' (FR-017)
    status: Mapped[str] = mapped_column(String(16), default="enabled", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow, onupdate=utcnow, nullable=False
    )

    permissions = relationship(
        "Permission", secondary=role_permission, back_populates="roles", lazy="selectin"
    )
    users = relationship("User", secondary=user_role, back_populates="roles")
