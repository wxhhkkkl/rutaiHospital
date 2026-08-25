"""Integration tests: patient management + masking flow (US4). T048."""
import pytest

pytestmark = pytest.mark.integration

PATIENT_PAYLOAD = {
    "name": "李芳", "gender": "F", "birth_date": "1990-01-01",
    "phone": "13912345678", "id_card_no": "110101199001011234", "medical_record_no": "MR000001",
}


def test_patient_crud_and_disable(client, admin):
    pid = client.post("/api/v1/patients", headers=admin["headers"], json=PATIENT_PAYLOAD).json()["id"]
    r = client.put(
        f"/api/v1/patients/{pid}",
        headers=admin["headers"],
        json={**PATIENT_PAYLOAD, "name": "李芳芳", "department_hint": None},
    )
    assert r.status_code == 200
    assert r.json()["name"] == "李芳芳"
    r = client.patch(f"/api/v1/patients/{pid}/status", headers=admin["headers"], json={"status": "disabled"})
    assert r.status_code == 200
    assert r.json()["status"] == "disabled"


def test_masking_applies_in_list_for_masked_user(client, admin, masked_user):
    client.post("/api/v1/patients", headers=admin["headers"], json=PATIENT_PAYLOAD)
    r = client.get("/api/v1/patients", headers=masked_user["headers"])
    item = r.json()["items"][0]
    assert item["phone"] == "139****5678"
    assert item["id_card_no"] == "110***********1234"
    assert "13912345678" not in r.text  # raw value never reaches the client (SC-010)


def test_masking_not_applied_for_full_user(client, admin, full_user):
    client.post("/api/v1/patients", headers=admin["headers"], json=PATIENT_PAYLOAD)
    r = client.get("/api/v1/patients", headers=full_user["headers"])
    item = r.json()["items"][0]
    assert item["phone"] == "13912345678"
