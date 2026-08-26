"""Contract tests: patient ratings (US5)."""
import pytest

pytestmark = pytest.mark.contract


def _finished_consultation(client, admin, online_doctor, patient_id):
    cid = client.post(
        "/api/v1/consultations",
        headers=admin["headers"],
        json={"type": "text", "patient_id": patient_id, "doctor_id": online_doctor["id"]},
    ).json()["id"]
    client.patch(f"/api/v1/consultations/{cid}/status", headers=admin["headers"], json={"status": "ongoing"})
    client.patch(f"/api/v1/consultations/{cid}/status", headers=admin["headers"], json={"status": "finished"})
    return cid


def test_rate_finished_consultation(client, admin, online_doctor, patient_id):
    cid = _finished_consultation(client, admin, online_doctor, patient_id)
    r = client.post(
        f"/api/v1/consultations/{cid}/rating",
        headers=admin["headers"],
        json={"score": 5, "comment": "很耐心"},
    )
    assert r.status_code == 201, r.text
    assert r.json()["rating"]["score"] == 5
    assert r.json()["rating"]["comment"] == "很耐心"


def test_rating_requires_finished(client, admin, online_doctor, patient_id):
    cid = client.post(
        "/api/v1/consultations",
        headers=admin["headers"],
        json={"type": "text", "patient_id": patient_id, "doctor_id": online_doctor["id"]},
    ).json()["id"]
    r = client.post(f"/api/v1/consultations/{cid}/rating", headers=admin["headers"], json={"score": 5})
    assert r.status_code == 409


def test_duplicate_rating_rejected(client, admin, online_doctor, patient_id):
    cid = _finished_consultation(client, admin, online_doctor, patient_id)
    assert client.post(f"/api/v1/consultations/{cid}/rating", headers=admin["headers"], json={"score": 4}).status_code == 201
    r = client.post(f"/api/v1/consultations/{cid}/rating", headers=admin["headers"], json={"score": 3})
    assert r.status_code == 409


def test_invalid_score_rejected(client, admin, online_doctor, patient_id):
    cid = _finished_consultation(client, admin, online_doctor, patient_id)
    r = client.post(f"/api/v1/consultations/{cid}/rating", headers=admin["headers"], json={"score": 9})
    assert r.status_code == 422


def test_list_ratings(client, admin, online_doctor, patient_id):
    cid = _finished_consultation(client, admin, online_doctor, patient_id)
    client.post(f"/api/v1/consultations/{cid}/rating", headers=admin["headers"], json={"score": 5})
    r = client.get("/api/v1/ratings", headers=admin["headers"], params={"doctor_id": online_doctor["id"]})
    assert r.status_code == 200, r.text
    assert r.json()["total"] == 1
    assert r.json()["items"][0]["score"] == 5
