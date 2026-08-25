"""Contract tests: patient endpoints incl. masking (contracts/api.md §患者). T047."""
import pytest

pytestmark = pytest.mark.contract

PATIENT_PAYLOAD = {
    "name": "李芳", "gender": "F", "birth_date": "1990-01-01",
    "phone": "13912345678", "id_card_no": "110101199001011234", "medical_record_no": "MR000001",
    "his_id": "HIS-PAT-0001",
}


def test_create_patient(client, admin):
    r = client.post("/api/v1/patients", headers=admin["headers"], json=PATIENT_PAYLOAD)
    assert r.status_code == 201, r.text
    assert r.json()["name"] == "李芳"


def test_missing_name_rejected(client, admin):
    r = client.post("/api/v1/patients", headers=admin["headers"], json={"gender": "F"})
    assert r.status_code == 422  # schema validation (required name)


def test_duplicate_identity(client, admin):
    assert client.post("/api/v1/patients", headers=admin["headers"], json=PATIENT_PAYLOAD).status_code == 201
    r = client.post("/api/v1/patients", headers=admin["headers"], json={**PATIENT_PAYLOAD, "name": "李四"})
    assert r.status_code == 409
    r = client.post(
        "/api/v1/patients",
        headers=admin["headers"],
        json={**PATIENT_PAYLOAD, "name": "李四", "id_card_no": "220202199202022222"},
    )
    assert r.status_code == 409  # medical_record_no still duplicate
    r = client.post(
        "/api/v1/patients",
        headers=admin["headers"],
        json={**PATIENT_PAYLOAD, "name": "李四", "id_card_no": "220202199202022222", "medical_record_no": "MR000002"},
    )
    assert r.status_code == 409  # his_id still duplicate


def test_masked_user_sees_masked_sensitive_fields(client, admin, masked_user):
    pid = client.post("/api/v1/patients", headers=admin["headers"], json=PATIENT_PAYLOAD).json()["id"]
    r = client.get(f"/api/v1/patients/{pid}", headers=masked_user["headers"])
    assert r.status_code == 200
    body = r.json()
    assert body["phone"] == "139****5678"  # mask keeps head 3 + tail 4
    assert body["id_card_no"] == "110***********1234"
    assert body["medical_record_no"] == "MR0*0001"


def test_full_user_sees_full_sensitive_fields(client, admin, full_user):
    pid = client.post("/api/v1/patients", headers=admin["headers"], json=PATIENT_PAYLOAD).json()["id"]
    r = client.get(f"/api/v1/patients/{pid}", headers=full_user["headers"])
    assert r.status_code == 200
    body = r.json()
    assert body["phone"] == "13912345678"
    assert body["id_card_no"] == "110101199001011234"


def test_patients_require_permission(client, masked_user):
    # masked_user has patient.view -> allowed
    assert client.get("/api/v1/patients", headers=masked_user["headers"]).status_code == 200
