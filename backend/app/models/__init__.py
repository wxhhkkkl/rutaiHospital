"""Import all models so SQLAlchemy metadata is fully registered."""
from app.models.audit import AuditLog
from app.models.consultation import Consultation
from app.models.consultation_message import ConsultationMessage
from app.models.department import Department
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.permission import Permission
from app.models.rating import Rating
from app.models.role import Role
from app.models.schedule import Schedule, ScheduleDoctor
from app.models.schedule_template import ScheduleTemplate
from app.models.schedule_template_day import ScheduleTemplateDay, ScheduleTemplateDayDoctor
from app.models.user import User

__all__ = [
    "AuditLog", "Consultation", "ConsultationMessage", "Department", "Doctor",
    "Patient", "Permission", "Rating", "Role", "Schedule", "ScheduleDoctor",
    "ScheduleTemplate", "ScheduleTemplateDay", "ScheduleTemplateDayDoctor", "User",
]
