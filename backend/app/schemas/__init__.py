"""Pydantic request/response schemas (contracts/api.md)."""
from datetime import date, datetime, time
from typing import Literal

from pydantic import BaseModel, ConfigDict

# --- Shared ---
VisibilityLevel = Literal["full", "masked"]


class Page(BaseModel):
    items: list
    total: int
    page: int
    page_size: int


# --- Auth (contracts §认证) ---
class LoginRequest(BaseModel):
    username: str
    password: str


class UserBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    display_name: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserBrief
    permissions: list[str] = []
    must_change_password: bool = False


class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str


class MeResponse(BaseModel):
    id: int
    username: str
    display_name: str
    permissions: list[str] = []
    must_change_password: bool = False


# --- Role ---
class RoleCreate(BaseModel):
    name: str
    code: str
    description: str | None = None
    data_visibility_level: VisibilityLevel = "masked"
    permission_codes: list[str] = []


class RoleUpdate(RoleCreate):
    pass


class RoleItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    code: str
    description: str | None
    is_system: bool
    data_visibility_level: str
    status: str


class RoleDetail(RoleItem):
    permission_codes: list[str] = []
    user_count: int = 0


class RoleStatusUpdate(BaseModel):
    status: Literal["enabled", "disabled"]


# --- User ---
class UserCreate(BaseModel):
    username: str
    display_name: str
    password: str
    role_ids: list[int] = []


class UserUpdate(BaseModel):
    display_name: str
    status: Literal["enabled", "disabled"]
    role_ids: list[int] = []


class UserItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    display_name: str
    status: str
    is_system: bool
    must_change_password: bool
    locked_until: datetime | None = None
    role_ids: list[int] = []
    created_at: datetime


class UserStatusUpdate(BaseModel):
    status: Literal["enabled", "disabled"]


class ResetPasswordRequest(BaseModel):
    new_password: str | None = None


class ResetPasswordResponse(BaseModel):
    temporary_password: str


# --- Department ---
class DepartmentCreate(BaseModel):
    name: str
    his_id: str | None = None


class DepartmentUpdate(DepartmentCreate):
    pass


class DepartmentItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    his_id: str | None
    status: str


class DepartmentStatusUpdate(BaseModel):
    status: Literal["enabled", "disabled"]


# --- Doctor ---
class DoctorCreate(BaseModel):
    name: str
    department_id: int
    title: str | None = None
    license_no: str | None = None
    phone: str | None = None
    account_id: int | None = None
    his_id: str | None = None
    can_online: bool = False


class DoctorUpdate(DoctorCreate):
    pass


class DoctorItem(BaseModel):
    id: int
    name: str
    department_id: int
    department_name: str | None = None
    title: str | None
    license_no: str | None
    phone: str | None
    account_id: int | None
    his_id: str | None
    can_online: bool
    status: str


class DoctorStatusUpdate(BaseModel):
    status: Literal["enabled", "disabled"]


# --- Patient ---
class PatientCreate(BaseModel):
    name: str
    gender: Literal["M", "F", "U"] | None = None
    birth_date: date | None = None
    phone: str | None = None
    id_card_no: str | None = None
    medical_record_no: str | None = None
    his_id: str | None = None


class PatientUpdate(PatientCreate):
    pass


class PatientItem(BaseModel):
    id: int
    name: str
    gender: str | None
    birth_date: date | None
    phone: str | None
    id_card_no: str | None
    medical_record_no: str | None
    his_id: str | None
    status: str


class PatientStatusUpdate(BaseModel):
    status: Literal["enabled", "disabled"]


# --- Audit ---
class AuditItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    actor_id: int | None
    actor_name: str
    module: str
    action: str
    target_type: str
    target_id: str | None
    changes: dict | None
    created_at: datetime


# --- Schedule template ---
class TemplateDayIn(BaseModel):
    weekday: int  # 1=Mon..7=Sun
    start_time: time  # "HH:MM"
    end_time: time  # "HH:MM"
    doctor_ids: list[int] = []


class ScheduleTemplateCreate(BaseModel):
    name: str
    days: list[TemplateDayIn] = []


class ScheduleTemplateUpdate(ScheduleTemplateCreate):
    pass


class ScheduleTemplateItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    status: str
    day_count: int = 0


class DoctorBrief(BaseModel):
    id: int
    name: str


class TemplateDayItem(BaseModel):
    weekday: int
    start_time: str  # "HH:MM"
    end_time: str  # "HH:MM"
    doctors: list[DoctorBrief] = []


class ScheduleTemplateDetail(BaseModel):
    id: int
    name: str
    status: str
    days: list[TemplateDayItem] = []


class ScheduleTemplateStatusUpdate(BaseModel):
    status: Literal["enabled", "disabled"]


class ScheduleTemplateApply(BaseModel):
    start_date: date
    end_date: date
    overwrite: bool = True


class ApplyResult(BaseModel):
    applied_days: int
    conflicts: int


# --- Schedule (calendar) ---
class ScheduleItem(BaseModel):
    id: int
    date: date
    start_time: str  # "HH:MM"
    end_time: str  # "HH:MM"
    source_template_id: int | None = None
    status: str
    doctors: list[DoctorBrief] = []


class SlotUpsert(BaseModel):
    start_time: time  # "HH:MM"
    end_time: time  # "HH:MM"
    doctor_ids: list[int] = []


# --- Consultation ---
class ConsultationCreate(BaseModel):
    type: Literal["text", "video", "phone"]
    patient_id: int
    doctor_id: int
    appointment_at: datetime | None = None
    appointment_duration: int = 30


class ConsultationItem(BaseModel):
    id: int
    type: str
    patient_name: str | None = None
    doctor_id: int
    doctor_name: str | None = None
    status: str
    appointment_at: datetime | None = None
    unread_count: int = 0
    created_at: datetime


class MessageItem(BaseModel):
    id: int
    sender: str
    content_type: str
    content: str
    is_read: bool
    sent_at: datetime


class ConsultationPatient(BaseModel):
    id: int
    name: str
    gender: str | None = None
    phone: str | None = None


class RatingItem(BaseModel):
    id: int
    consultation_id: int
    patient_name: str | None = None
    doctor_name: str | None = None
    score: int
    comment: str | None = None
    created_at: datetime


class ConsultationDetail(BaseModel):
    id: int
    type: str
    patient: ConsultationPatient | None = None
    doctor_id: int
    doctor_name: str | None = None
    status: str
    appointment_at: datetime | None = None
    started_at: datetime | None = None
    ended_at: datetime | None = None
    messages: list[MessageItem] = []
    rating: RatingItem | None = None


class MessageCreate(BaseModel):
    sender: Literal["patient", "doctor"]
    content_type: Literal["text", "image"]
    content: str


class ConsultationStatusUpdate(BaseModel):
    status: Literal["pending", "ongoing", "finished"]


# --- Rating ---
class RatingCreate(BaseModel):
    score: int
    comment: str | None = None


class ReadResult(BaseModel):
    marked: int


class VideoRoomIn(BaseModel):
    trtc_room_id: str


# --- Workbench ---
class WorkbenchOverview(BaseModel):
    today_schedule: list[dict] = []
    upcoming_schedule: list[dict] = []
    pending_consultations: list[dict] = []
    phone_appointments_today: list[dict] = []
    total_unread: int = 0
