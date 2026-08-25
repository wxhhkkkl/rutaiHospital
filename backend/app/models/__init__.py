"""Import all models so SQLAlchemy metadata is fully registered."""
from app.models.audit import AuditLog
from app.models.department import Department
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.permission import Permission
from app.models.role import Role
from app.models.user import User

__all__ = ["AuditLog", "Department", "Doctor", "Patient", "Permission", "Role", "User"]
