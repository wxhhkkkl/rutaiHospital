"""Patient endpoints (contracts §患者). Sensitive fields masked per role (FR-017)."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.permissions import require_permission
from app.models.user import User
from app.schemas import Page, PatientCreate, PatientItem, PatientStatusUpdate, PatientUpdate
from app.services import patient_service

router = APIRouter(tags=["patients"])


@router.get("/patients", response_model=Page)
def list_patients(
    keyword: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(require_permission("patient.view")),
    db: Session = Depends(get_db),
):
    rows, total = patient_service.list_patients(db, keyword=keyword, page=page, page_size=page_size)
    items = [patient_service.serialize_patient(db, p, user) for p in rows]
    return Page(items=[PatientItem.model_validate(i) for i in items], total=total, page=page, page_size=page_size)


@router.post("/patients", response_model=PatientItem, status_code=201)
def create_patient(
    body: PatientCreate,
    user: User = Depends(require_permission("patient.create")),
    db: Session = Depends(get_db),
):
    patient = patient_service.create_patient(
        db, name=body.name, gender=body.gender, birth_date=body.birth_date,
        phone=body.phone, id_card_no=body.id_card_no, medical_record_no=body.medical_record_no,
        his_id=body.his_id, actor=user,
    )
    return PatientItem.model_validate(patient_service.serialize_patient(db, patient, user))


@router.get("/patients/{patient_id}", response_model=PatientItem)
def get_patient(
    patient_id: int,
    user: User = Depends(require_permission("patient.view")),
    db: Session = Depends(get_db),
):
    patient = patient_service.get_patient(db, patient_id)
    return PatientItem.model_validate(patient_service.serialize_patient(db, patient, user))


@router.put("/patients/{patient_id}", response_model=PatientItem)
def update_patient(
    patient_id: int,
    body: PatientUpdate,
    user: User = Depends(require_permission("patient.edit")),
    db: Session = Depends(get_db),
):
    patient = patient_service.update_patient(
        db, patient_service.get_patient(db, patient_id),
        name=body.name, gender=body.gender, birth_date=body.birth_date,
        phone=body.phone, id_card_no=body.id_card_no, medical_record_no=body.medical_record_no,
        his_id=body.his_id, actor=user,
    )
    return PatientItem.model_validate(patient_service.serialize_patient(db, patient, user))


@router.patch("/patients/{patient_id}/status", response_model=PatientItem)
def set_patient_status(
    patient_id: int,
    body: PatientStatusUpdate,
    user: User = Depends(require_permission("patient.disable")),
    db: Session = Depends(get_db),
):
    patient = patient_service.set_patient_status(
        db, patient_service.get_patient(db, patient_id), status=body.status, actor=user
    )
    return PatientItem.model_validate(patient_service.serialize_patient(db, patient, user))
