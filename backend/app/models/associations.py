"""Many-to-many association tables (data-model.md §4/§5)."""
from sqlalchemy import Column, ForeignKey, Integer, Table

from app.core.db import Base

user_role = Table(
    "sys_user_role",
    Base.metadata,
    Column("user_id", Integer, ForeignKey("sys_user.id"), primary_key=True),
    Column("role_id", Integer, ForeignKey("sys_role.id"), primary_key=True),
)

role_permission = Table(
    "sys_role_permission",
    Base.metadata,
    Column("role_id", Integer, ForeignKey("sys_role.id"), primary_key=True),
    Column("permission_id", Integer, ForeignKey("sys_permission.id"), primary_key=True),
)
