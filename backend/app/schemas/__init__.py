"""Pydantic request/response schemas (contracts/api.md)."""
from datetime import date, datetime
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
