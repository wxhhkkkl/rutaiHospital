"""Contract tests: schedule templates + calendar slots (US1)."""
import pytest

from tests.conftest import _make_online_doctor

pytestmark = pytest.mark.contract


def _template_payload(*, name="周模板", doctor_ids, days=None):
    if days is None:
        days = [
            {"weekday": 1, "start_time": "08:00", "end_time": "12:00", "doctor_ids": list(doctor_ids)},
            {"weekday": 2, "start_time": "14:00", "end_time": "18:00", "doctor_ids": list(doctor_ids)},
        ]
    return {"name": name, "days": days}


def _apply(client, admin, tpl_id, *, start="2026-09-07", end="2026-09-13", overwrite=True):
    r = client.post(
        f"/api/v1/schedule-templates/{tpl_id}/apply",
        headers=admin["headers"],
        json={"start_date": start, "end_date": end, "overwrite": overwrite},
    )
    assert r.status_code == 200, r.text
    return r.json()


def _calendar(client, admin, *, start="2026-09-07", end="2026-09-13"):
    return client.get(
        "/api/v1/schedules", headers=admin["headers"],
        params={"start_date": start, "end_date": end},
    ).json()["items"]


def test_create_template(client, admin, online_doctor):
    payload = _template_payload(doctor_ids=[online_doctor["id"]])
    r = client.post("/api/v1/schedule-templates", headers=admin["headers"], json=payload)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["name"] == "周模板"
    assert len(body["days"]) == 2
    assert body["days"][0]["start_time"] == "08:00"
    assert body["days"][0]["end_time"] == "12:00"
    assert body["days"][0]["doctors"][0]["name"] == "值班医生"


def test_duplicate_template_name(client, admin, online_doctor):
    payload = _template_payload(doctor_ids=[online_doctor["id"]])
    assert client.post("/api/v1/schedule-templates", headers=admin["headers"], json=payload).status_code == 201
    r = client.post("/api/v1/schedule-templates", headers=admin["headers"], json=payload)
    assert r.status_code == 409


def test_template_duplicate_slot_conflict(client, admin, online_doctor):
    # same (weekday, start_time, end_time) twice within one template -> conflict (FR-006)
    days = [
        {"weekday": 1, "start_time": "08:00", "end_time": "12:00", "doctor_ids": [online_doctor["id"]]},
        {"weekday": 1, "start_time": "08:00", "end_time": "12:00", "doctor_ids": [online_doctor["id"]]},
    ]
    r = client.post(
        "/api/v1/schedule-templates", headers=admin["headers"],
        json=_template_payload(name="冲突模板", doctor_ids=[online_doctor["id"]], days=days),
    )
    assert r.status_code == 409


def test_template_same_start_different_end_allowed(client, admin, online_doctor):
    # 同一星期同一开始时间、不同结束时间、不同医生 -> 允许（医生各自灵活时段）
    another = _make_online_doctor(client, admin, name="另一医生")
    days = [
        {"weekday": 1, "start_time": "08:00", "end_time": "10:00", "doctor_ids": [online_doctor["id"]]},
        {"weekday": 1, "start_time": "08:00", "end_time": "11:00", "doctor_ids": [another["id"]]},
    ]
    r = client.post(
        "/api/v1/schedule-templates", headers=admin["headers"],
        json=_template_payload(name="并行时段", doctor_ids=[online_doctor["id"]], days=days),
    )
    assert r.status_code == 201, r.text


def test_template_same_doctor_overlap_conflict(client, admin, online_doctor):
    # same doctor in overlapping windows within one template -> conflict
    days = [
        {"weekday": 1, "start_time": "08:00", "end_time": "12:00", "doctor_ids": [online_doctor["id"]]},
        {"weekday": 1, "start_time": "10:00", "end_time": "14:00", "doctor_ids": [online_doctor["id"]]},
    ]
    r = client.post(
        "/api/v1/schedule-templates", headers=admin["headers"],
        json=_template_payload(name="重叠冲突", doctor_ids=[online_doctor["id"]], days=days),
    )
    assert r.status_code == 409


def test_template_different_doctor_overlap_allowed(client, admin, online_doctor):
    another = _make_online_doctor(client, admin, name="另一医生")
    days = [
        {"weekday": 1, "start_time": "08:00", "end_time": "12:00", "doctor_ids": [online_doctor["id"]]},
        {"weekday": 1, "start_time": "10:00", "end_time": "14:00", "doctor_ids": [another["id"]]},
    ]
    r = client.post(
        "/api/v1/schedule-templates", headers=admin["headers"],
        json=_template_payload(name="重叠允许", doctor_ids=[online_doctor["id"]], days=days),
    )
    assert r.status_code == 201, r.text


def test_doctor_not_online_rejected(client, admin):
    # a doctor without can_online cannot be scheduled (FR-017)
    dept = client.post("/api/v1/departments", headers=admin["headers"], json={"name": "普通科"}).json()
    offline = client.post(
        "/api/v1/doctors",
        headers=admin["headers"],
        json={"name": "普通医生", "department_id": dept["id"], "can_online": False},
    ).json()
    payload = _template_payload(doctor_ids=[offline["id"]])
    r = client.post("/api/v1/schedule-templates", headers=admin["headers"], json=payload)
    assert r.status_code == 422


def test_list_templates(client, admin, online_doctor):
    payload = _template_payload(doctor_ids=[online_doctor["id"]])
    client.post("/api/v1/schedule-templates", headers=admin["headers"], json=payload)
    r = client.get("/api/v1/schedule-templates", headers=admin["headers"])
    assert r.status_code == 200
    assert r.json()["total"] == 1
    assert r.json()["items"][0]["day_count"] == 2


def test_apply_template_to_range(client, admin, online_doctor):
    tpl = client.post(
        "/api/v1/schedule-templates", headers=admin["headers"],
        json=_template_payload(doctor_ids=[online_doctor["id"]]),
    ).json()
    result = _apply(client, admin, tpl["id"])
    assert result["applied_days"] == 2  # 周一 08:00 + 周二 14:00


def test_schedules_calendar(client, admin, online_doctor):
    tpl = client.post(
        "/api/v1/schedule-templates", headers=admin["headers"],
        json=_template_payload(doctor_ids=[online_doctor["id"]]),
    ).json()
    _apply(client, admin, tpl["id"])
    items = _calendar(client, admin)
    assert len(items) == 2
    assert items[0]["doctors"][0]["name"] == "值班医生"


def test_multi_doctor_slot_round_trip(client, admin, online_doctor):
    another = _make_online_doctor(client, admin, name="二号医生")
    tpl = client.post(
        "/api/v1/schedule-templates", headers=admin["headers"],
        json=_template_payload(doctor_ids=[online_doctor["id"], another["id"]]),
    ).json()
    _apply(client, admin, tpl["id"])
    items = _calendar(client, admin)
    assert len(items) == 2
    names = {d["name"] for d in items[0]["doctors"]}
    assert names == {"值班医生", "二号医生"}


def test_flexible_time_slot(client, admin, online_doctor):
    days = [
        {"weekday": 1, "start_time": "08:00", "end_time": "11:30", "doctor_ids": [online_doctor["id"]]},
    ]
    tpl = client.post(
        "/api/v1/schedule-templates", headers=admin["headers"],
        json=_template_payload(doctor_ids=[online_doctor["id"]], days=days),
    ).json()
    _apply(client, admin, tpl["id"])
    items = _calendar(client, admin)
    assert len(items) == 1
    assert items[0]["start_time"] == "08:00"
    assert items[0]["end_time"] == "11:30"


def test_overlapping_slots_allowed_different_doctors(client, admin, online_doctor):
    another = _make_online_doctor(client, admin, name="二号医生")
    r1 = client.post(
        "/api/v1/schedules/date/2026-09-07/slots", headers=admin["headers"],
        json={"start_time": "08:00", "end_time": "12:00", "doctor_ids": [online_doctor["id"]]},
    )
    assert r1.status_code == 201, r1.text
    r2 = client.post(
        "/api/v1/schedules/date/2026-09-07/slots", headers=admin["headers"],
        json={"start_time": "10:00", "end_time": "14:00", "doctor_ids": [another["id"]]},
    )
    assert r2.status_code == 201, r2.text
    assert len(_calendar(client, admin)) == 2


def test_same_start_different_end_allowed(client, admin, online_doctor):
    # 王医生 08:00-10:00，李医生 08:00-11:00，同一起始时间不冲突
    another = _make_online_doctor(client, admin, name="二号医生")
    r1 = client.post(
        "/api/v1/schedules/date/2026-09-07/slots", headers=admin["headers"],
        json={"start_time": "08:00", "end_time": "10:00", "doctor_ids": [online_doctor["id"]]},
    )
    assert r1.status_code == 201, r1.text
    r2 = client.post(
        "/api/v1/schedules/date/2026-09-07/slots", headers=admin["headers"],
        json={"start_time": "08:00", "end_time": "11:00", "doctor_ids": [another["id"]]},
    )
    assert r2.status_code == 201, r2.text
    assert len(_calendar(client, admin)) == 2


def test_identical_slot_duplicate_rejected(client, admin, online_doctor):
    # 完全相同（同起止时间）的时段视为重复；不同医生也需合并到同一时段
    another = _make_online_doctor(client, admin, name="二号医生")
    r1 = client.post(
        "/api/v1/schedules/date/2026-09-07/slots", headers=admin["headers"],
        json={"start_time": "08:00", "end_time": "10:00", "doctor_ids": [online_doctor["id"]]},
    )
    assert r1.status_code == 201, r1.text
    r2 = client.post(
        "/api/v1/schedules/date/2026-09-07/slots", headers=admin["headers"],
        json={"start_time": "08:00", "end_time": "10:00", "doctor_ids": [another["id"]]},
    )
    assert r2.status_code == 409


def test_same_doctor_overlap_rejected(client, admin, online_doctor):
    r1 = client.post(
        "/api/v1/schedules/date/2026-09-07/slots", headers=admin["headers"],
        json={"start_time": "08:00", "end_time": "12:00", "doctor_ids": [online_doctor["id"]]},
    )
    assert r1.status_code == 201, r1.text
    r2 = client.post(
        "/api/v1/schedules/date/2026-09-07/slots", headers=admin["headers"],
        json={"start_time": "10:00", "end_time": "14:00", "doctor_ids": [online_doctor["id"]]},
    )
    assert r2.status_code == 409


def test_doctor_multiple_non_overlapping_slots(client, admin, online_doctor):
    for st, et in [("08:00", "12:00"), ("12:00", "14:00"), ("15:00", "17:00")]:
        r = client.post(
            "/api/v1/schedules/date/2026-09-07/slots", headers=admin["headers"],
            json={"start_time": st, "end_time": et, "doctor_ids": [online_doctor["id"]]},
        )
        assert r.status_code == 201, r.text


def test_slot_update_replaces_doctors(client, admin, online_doctor):
    another = _make_online_doctor(client, admin, name="二号医生")
    r = client.post(
        "/api/v1/schedules/date/2026-09-07/slots", headers=admin["headers"],
        json={"start_time": "08:00", "end_time": "12:00", "doctor_ids": [online_doctor["id"]]},
    )
    assert r.status_code == 201, r.text
    slot_id = r.json()["id"]
    r2 = client.put(
        f"/api/v1/schedules/slots/{slot_id}", headers=admin["headers"],
        json={"start_time": "09:00", "end_time": "13:00", "doctor_ids": [another["id"]]},
    )
    assert r2.status_code == 200, r2.text
    assert r2.json()["start_time"] == "09:00"
    assert r2.json()["doctors"][0]["name"] == "二号医生"
    items = _calendar(client, admin)
    assert items[0]["start_time"] == "09:00"
    assert items[0]["doctors"][0]["id"] == another["id"]


def test_schedules_require_permission(client, masked_user):
    r = client.get("/api/v1/schedule-templates", headers=masked_user["headers"])
    assert r.status_code == 403
