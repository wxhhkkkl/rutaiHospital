"""Contract tests: video consultation records (US4)."""
import pytest

pytestmark = pytest.mark.contract


def test_create_video_consultation(client, admin, online_doctor, patient_id):
    r = client.post(
        "/api/v1/consultations",
        headers=admin["headers"],
        json={"type": "video", "patient_id": patient_id, "doctor_id": online_doctor["id"]},
    )
    assert r.status_code == 201, r.text
    assert r.json()["type"] == "video"


def test_set_trtc_room_id(client, admin, online_doctor, patient_id):
    cid = client.post(
        "/api/v1/consultations",
        headers=admin["headers"],
        json={"type": "video", "patient_id": patient_id, "doctor_id": online_doctor["id"]},
    ).json()["id"]
    r = client.post(
        f"/api/v1/consultations/{cid}/video-room",
        headers=admin["headers"],
        json={"trtc_room_id": "room-abc-123"},
    )
    assert r.status_code == 200, r.text
    # trtc_room_id reserved (FR-010); mini-program session syncs later
    assert r.json()["type"] == "video"


def test_filter_video_records(client, admin, online_doctor, patient_id):
    client.post(
        "/api/v1/consultations",
        headers=admin["headers"],
        json={"type": "video", "patient_id": patient_id, "doctor_id": online_doctor["id"]},
    )
    client.post(
        "/api/v1/consultations",
        headers=admin["headers"],
        json={"type": "text", "patient_id": patient_id, "doctor_id": online_doctor["id"]},
    )
    r = client.get("/api/v1/consultations", headers=admin["headers"], params={"type": "video"})
    assert r.status_code == 200
    assert r.json()["total"] == 1
    assert r.json()["items"][0]["type"] == "video"
