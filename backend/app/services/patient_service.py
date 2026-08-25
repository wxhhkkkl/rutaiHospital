"""Patient management (US4, FR-008/017). Soft-disable only + sensitive-field masking."""
from datetime import date

from fastapi import HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.masking import mask_sensitive_fields
from app.core.pagination import paginate
from app.models.patient import Patient
from app.models.role import Role
from app.models.user import User
from app.services import audit_service


def get_user_visibility(db: Session, user: User) -> str:
    """Effective patient-data visibility for a user: 'full' if any enabled role is full (FR-017)."""
    levels = db.execute(
        select(Role.data_visibility_level)
        .join(Role.users)
        .where(Role.status == "enabled", User.id == user.id)
    ).scalars().all()
    return "full" if "full" in levels else "masked"


def serialize_patient(db: Session, patient: Patient, user: User) -> dict:
    data = {
        "id": patient.id,
        "name": patient.name,
        "gender": patient.gender,
        "birth_date": patient.birth_date.isoformat() if patient.birth_date else None,
        "phone": patient.phone,
        "id_card_no": patient.id_card_no,
        "medical_record_no": patient.medical_record_no,
        "his_id": patient.his_id,
        "status": patient.status,
    }
    if get_user_visibility(db, user) == "masked":
        data = mask_sensitive_fields(data)
    return data


def list_patients(db: Session, *, keyword: str | None = None, page: int = 1, page_size: int = 20):
    stmt = select(Patient)
    if keyword:
        like = f"%{keyword}%"
        stmt = stmt.where(
            or_(
                Patient.name.like(like),
                Patient.id_card_no.like(like),
                Patient.medical_record_no.like(like),
            )
        )
    stmt = stmt.order_by(Patient.id)
    rows, total = paginate(db, stmt, page, page_size)
    return rows, total


def get_patient(db: Session, patient_id: int) -> Patient:
    patient = db.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="患者不存在")
    return patient


def create_patient(
    db: Session,
    *,
    name: str,
    gender: str | None,
    birth_date: date | None,
    phone: str | None,
    id_card_no: str | None,
    medical_record_no: str | None,
    his_id: str | None,
    actor: User,
) -> Patient:
    if not name:
        raise HTTPException(status_code=400, detail="姓名必填")
    _check_duplicates(
        db, exclude_id=None, id_card_no=id_card_no,
        medical_record_no=medical_record_no, his_id=his_id,
    )
    patient = Patient(
        name=name, gender=gender, birth_date=birth_date, phone=phone,
        id_card_no=id_card_no, medical_record_no=medical_record_no,
        his_id=his_id, status="enabled",
    )
    db.add(patient)
    db.flush()
    audit_service.write_audit(
        db, actor=actor, module="patient", action="create", target_type="patient",
        target_id=patient.id, changes={"after": {"name": name}},
    )
    db.commit()
    db.refresh(patient)
    return patient


def update_patient(
    db: Session,
    patient: Patient,
    *,
    name: str,
    gender: str | None,
    birth_date: date | None,
    phone: str | None,
    id_card_no: str | None,
    medical_record_no: str | None,
    his_id: str | None,
    actor: User,
) -> Patient:
    if not name:
        raise HTTPException(status_code=400, detail="姓名必填")
    _check_duplicates(
        db, exclude_id=patient.id, id_card_no=id_card_no,
        medical_record_no=medical_record_no, his_id=his_id,
    )
    patient.name = name
    patient.gender = gender
    patient.birth_date = birth_date
    patient.phone = phone
    patient.id_card_no = id_card_no
    patient.medical_record_no = medical_record_no
    patient.his_id = his_id
    audit_service.write_audit(
        db, actor=actor, module="patient", action="edit", target_type="patient",
        target_id=patient.id, changes={"after": {"name": name}},
    )
    db.commit()
    db.refresh(patient)
    return patient


def set_patient_status(db: Session, patient: Patient, *, status: str, actor: User) -> Patient:
    old = patient.status
    patient.status = status
    audit_service.write_audit(
        db, actor=actor, module="patient", action="disable" if status == "disabled" else "enable",
        target_type="patient", target_id=patient.id,
        changes={"before": {"status": old}, "after": {"status": status}},
    )
    db.commit()
    db.refresh(patient)
    return patient


def _check_duplicates(
    db: Session, *, exclude_id: int | None, id_card_no: str | None,
    medical_record_no: str | None, his_id: str | None,
) -> None:
    if id_card_no:
        stmt = select(Patient.id).where(Patient.id_card_no == id_card_no)
        if exclude_id is not None:
            stmt = stmt.where(Patient.id != exclude_id)
        if db.execute(stmt).first():
            raise HTTPException(status_code=409, detail="证件号已存在")
    if medical_record_no:
        stmt = select(Patient.id).where(Patient.medical_record_no == medical_record_no)
        if exclude_id is not None:
            stmt = stmt.where(Patient.id != exclude_id)
        if db.execute(stmt).first():
            raise HTTPException(status_code=409, detail="病历号已存在")
    if his_id:
        stmt = select(Patient.id).where(Patient.his_id == his_id)
        if exclude_id is not None:
            stmt = stmt.where(Patient.id != exclude_id)
        if db.execute(stmt).first():
            raise HTTPException(status_code=409, detail="HIS ID 已存在")
