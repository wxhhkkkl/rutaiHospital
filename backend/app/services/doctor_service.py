"""Doctor management (医生管理). Doctor belongs to a department; his_id keeps HIS mapping."""
from fastapi import HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.pagination import paginate
from app.models.department import Department
from app.models.doctor import Doctor
from app.models.user import User
from app.services import audit_service


def list_doctors(db: Session, *, keyword: str | None = None, page: int = 1, page_size: int = 20):
    stmt = select(Doctor)
    if keyword:
        like = f"%{keyword}%"
        stmt = stmt.where(
            or_(Doctor.name.like(like), Doctor.license_no.like(like), Doctor.his_id.like(like))
        )
    stmt = stmt.order_by(Doctor.id)
    return paginate(db, stmt, page, page_size)


def get_doctor(db: Session, doctor_id: int) -> Doctor:
    doctor = db.get(Doctor, doctor_id)
    if doctor is None:
        raise HTTPException(status_code=404, detail="医生不存在")
    return doctor


def create_doctor(
    db: Session,
    *,
    name: str,
    department_id: int,
    title: str | None,
    license_no: str | None,
    phone: str | None,
    account_id: int | None,
    his_id: str | None,
    can_online: bool,
    actor: User,
) -> Doctor:
    if not name:
        raise HTTPException(status_code=400, detail="姓名必填")
    _ensure_department(db, department_id)
    if license_no and db.execute(select(Doctor.id).where(Doctor.license_no == license_no)).first():
        raise HTTPException(status_code=409, detail="执业证号已存在")
    if his_id and db.execute(select(Doctor.id).where(Doctor.his_id == his_id)).first():
        raise HTTPException(status_code=409, detail="HIS ID 已存在")
    _ensure_account_available(db, account_id)
    doctor = Doctor(
        name=name, department_id=department_id, title=title, license_no=license_no,
        phone=phone, account_id=account_id, his_id=his_id, can_online=can_online,
        status="enabled",
    )
    db.add(doctor)
    db.flush()
    audit_service.write_audit(
        db, actor=actor, module="doctor", action="create", target_type="doctor",
        target_id=doctor.id, changes={"after": {"name": name, "department_id": department_id}},
    )
    db.commit()
    db.refresh(doctor)
    return doctor


def update_doctor(
    db: Session,
    doctor: Doctor,
    *,
    name: str,
    department_id: int,
    title: str | None,
    license_no: str | None,
    phone: str | None,
    account_id: int | None,
    his_id: str | None,
    can_online: bool,
    actor: User,
) -> Doctor:
    if not name:
        raise HTTPException(status_code=400, detail="姓名必填")
    _ensure_department(db, department_id)
    if license_no:
        dup = db.execute(
            select(Doctor.id).where(Doctor.id != doctor.id, Doctor.license_no == license_no)
        ).first()
        if dup:
            raise HTTPException(status_code=409, detail="执业证号已存在")
    if his_id:
        dup = db.execute(
            select(Doctor.id).where(Doctor.id != doctor.id, Doctor.his_id == his_id)
        ).first()
        if dup:
            raise HTTPException(status_code=409, detail="HIS ID 已存在")
    _ensure_account_available(db, account_id, exclude_doctor_id=doctor.id)
    doctor.name = name
    doctor.department_id = department_id
    doctor.title = title
    doctor.license_no = license_no
    doctor.phone = phone
    doctor.account_id = account_id
    doctor.his_id = his_id
    doctor.can_online = can_online
    audit_service.write_audit(
        db, actor=actor, module="doctor", action="edit", target_type="doctor",
        target_id=doctor.id, changes={"after": {"name": name, "department_id": department_id}},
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


def _ensure_department(db: Session, department_id: int) -> None:
    if db.get(Department, department_id) is None:
        raise HTTPException(status_code=422, detail="科室不存在")


def _ensure_account_available(db: Session, account_id: int | None, exclude_doctor_id: int | None = None) -> None:
    """A login account can only be bound to one doctor."""
    if account_id is None:
        return
    stmt = select(Doctor.id).where(Doctor.account_id == account_id)
    if exclude_doctor_id is not None:
        stmt = stmt.where(Doctor.id != exclude_doctor_id)
    if db.execute(stmt).first():
        raise HTTPException(status_code=409, detail="该登录账户已绑定其他医生")
