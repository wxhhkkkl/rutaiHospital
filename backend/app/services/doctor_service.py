"""Doctor management (US3, FR-007). Soft-disable only."""
from fastapi import HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.pagination import paginate
from app.models.doctor import Doctor
from app.models.user import User
from app.services import audit_service


def list_doctors(db: Session, *, keyword: str | None = None, page: int = 1, page_size: int = 20):
    stmt = select(Doctor)
    if keyword:
        like = f"%{keyword}%"
        stmt = stmt.where(
            or_(Doctor.name.like(like), Doctor.department.like(like), Doctor.license_no.like(like))
        )
    stmt = stmt.order_by(Doctor.id)
    rows, total = paginate(db, stmt, page, page_size)
    return rows, total


def get_doctor(db: Session, doctor_id: int) -> Doctor:
    doctor = db.get(Doctor, doctor_id)
    if doctor is None:
        raise HTTPException(status_code=404, detail="医生不存在")
    return doctor


def create_doctor(
    db: Session,
    *,
    name: str,
    department: str,
    title: str | None,
    license_no: str | None,
    phone: str | None,
    account_id: int | None,
    actor: User,
) -> Doctor:
    if not name or not department:
        raise HTTPException(status_code=400, detail="姓名与所属科室为必填")
    if license_no and db.execute(select(Doctor.id).where(Doctor.license_no == license_no)).first():
        raise HTTPException(status_code=409, detail="执业证号已存在")
    doctor = Doctor(
        name=name, department=department, title=title,
        license_no=license_no, phone=phone, account_id=account_id, status="enabled",
    )
    db.add(doctor)
    db.flush()
    audit_service.write_audit(
        db, actor=actor, module="doctor", action="create", target_type="doctor",
        target_id=doctor.id, changes={"after": {"name": name, "department": department}},
    )
    db.commit()
    db.refresh(doctor)
    return doctor


def update_doctor(
    db: Session,
    doctor: Doctor,
    *,
    name: str,
    department: str,
    title: str | None,
    license_no: str | None,
    phone: str | None,
    account_id: int | None,
    actor: User,
) -> Doctor:
    if not name or not department:
        raise HTTPException(status_code=400, detail="姓名与所属科室为必填")
    if license_no:
        dup = db.execute(
            select(Doctor.id).where(Doctor.id != doctor.id, Doctor.license_no == license_no)
        ).first()
        if dup:
            raise HTTPException(status_code=409, detail="执业证号已存在")
    doctor.name = name
    doctor.department = department
    doctor.title = title
    doctor.license_no = license_no
    doctor.phone = phone
    doctor.account_id = account_id
    audit_service.write_audit(
        db, actor=actor, module="doctor", action="edit", target_type="doctor",
        target_id=doctor.id, changes={"after": {"name": name, "department": department}},
    )
    db.commit()
    db.refresh(doctor)
    return doctor


def set_doctor_status(db: Session, doctor: Doctor, *, status: str, actor: User) -> Doctor:
    old = doctor.status
    doctor.status = status
    audit_service.write_audit(
        db, actor=actor, module="doctor", action="disable" if status == "disabled" else "enable",
        target_type="doctor", target_id=doctor.id,
        changes={"before": {"status": old}, "after": {"status": status}},
    )
    db.commit()
    db.refresh(doctor)
    return doctor
