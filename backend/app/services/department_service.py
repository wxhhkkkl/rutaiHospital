"""Department management (科室管理). his_id keeps the HIS mapping for future sync."""
from fastapi import HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.pagination import paginate
from app.models.department import Department
from app.models.user import User
from app.services import audit_service


def list_departments(db: Session, *, keyword: str | None = None, page: int = 1, page_size: int = 20):
    stmt = select(Department)
    if keyword:
        like = f"%{keyword}%"
        stmt = stmt.where(or_(Department.name.like(like), Department.his_id.like(like)))
    stmt = stmt.order_by(Department.id)
    return paginate(db, stmt, page, page_size)


def get_department(db: Session, department_id: int) -> Department:
    dept = db.get(Department, department_id)
    if dept is None:
        raise HTTPException(status_code=404, detail="科室不存在")
    return dept


def create_department(
    db: Session, *, name: str, his_id: str | None, actor: User
) -> Department:
    if db.execute(select(Department.id).where(Department.name == name)).first():
        raise HTTPException(status_code=409, detail="科室名称已存在")
    if his_id and db.execute(select(Department.id).where(Department.his_id == his_id)).first():
        raise HTTPException(status_code=409, detail="HIS ID 已存在")
    dept = Department(name=name, his_id=his_id, status="enabled")
    db.add(dept)
    db.flush()
    audit_service.write_audit(
        db, actor=actor, module="department", action="create", target_type="department",
        target_id=dept.id, changes={"after": {"name": name, "his_id": his_id}},
    )
    db.commit()
    db.refresh(dept)
    return dept


def update_department(
    db: Session, dept: Department, *, name: str, his_id: str | None, actor: User
) -> Department:
    dup = db.execute(
        select(Department.id).where(Department.id != dept.id, Department.name == name)
    ).first()
    if dup:
        raise HTTPException(status_code=409, detail="科室名称已存在")
    if his_id:
        dup = db.execute(
            select(Department.id).where(Department.id != dept.id, Department.his_id == his_id)
        ).first()
        if dup:
            raise HTTPException(status_code=409, detail="HIS ID 已存在")
    dept.name = name
    dept.his_id = his_id
    audit_service.write_audit(
        db, actor=actor, module="department", action="edit", target_type="department",
        target_id=dept.id, changes={"after": {"name": name, "his_id": his_id}},
    )
    db.commit()
    db.refresh(dept)
    return dept


def set_department_status(db: Session, dept: Department, *, status: str, actor: User) -> Department:
    old = dept.status
    dept.status = status
    audit_service.write_audit(
        db, actor=actor, module="department",
        action="disable" if status == "disabled" else "enable",
        target_type="department", target_id=dept.id,
        changes={"before": {"status": old}, "after": {"status": status}},
    )
    db.commit()
    db.refresh(dept)
    return dept
