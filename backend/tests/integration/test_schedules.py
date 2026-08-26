"""Integration tests: scheduling flow (US1)."""
import pytest

pytestmark = pytest.mark.integration


def _calendar(client, admin, start="2026-09-07", end="2026-09-20"):
    return client.get(
        "/api/v1/schedules", headers=admin["headers"],
        params={"start_date": start, "end_date": end},
    ).json()["items"]


def test_full_scheduling_lifecycle(client, admin, online_doctor):
    # 1. create template for Mon-Fri 08:00-12:00
    payload = {
        "name": "门诊模板",
        "days": [
            {"weekday": wd, "start_time": "08:00", "end_time": "12:00",
             "doctor_ids": [online_doctor["id"]]}
            for wd in range(1, 6)
        ],
    }
    tpl = client.post("/api/v1/schedule-templates", headers=admin["headers"], json=payload)
    assert tpl.status_code == 201, tpl.text
    tpl_id = tpl.json()["id"]

    # 2. apply to 2 weeks (Sep 7-20, 2026)
    r = client.post(
        f"/api/v1/schedule-templates/{tpl_id}/apply",
        headers=admin["headers"],
        json={"start_date": "2026-09-07", "end_date": "2026-09-20", "overwrite": True},
    )
    assert r.status_code == 200, r.text
    assert r.json()["applied_days"] == 10  # 5 weekdays x 2 weeks

    # 3. single-day adjust (move Monday morning slot to another doctor)
    another = client.post(
        "/api/v1/doctors",
        headers=admin["headers"],
        json={
            "name": "替换医生",
            "department_id": client.get("/api/v1/departments", headers=admin["headers"]).json()["items"][0]["id"],
            "can_online": True,
        },
    ).json()
    monday_slot = next(
        i for i in _calendar(client, admin)
        if i["date"] == "2026-09-07" and i["start_time"] == "08:00"
    )
    r = client.put(
        f"/api/v1/schedules/slots/{monday_slot['id']}",
        headers=admin["headers"],
        json={"start_time": "08:00", "end_time": "12:00", "doctor_ids": [another["id"]]},
    )
    assert r.status_code == 200, r.text
    assert r.json()["doctors"][0]["name"] == "替换医生"

    # 4. re-apply with overwrite restores template everywhere
    r = client.post(
        f"/api/v1/schedule-templates/{tpl_id}/apply",
        headers=admin["headers"],
        json={"start_date": "2026-09-07", "end_date": "2026-09-20", "overwrite": True},
    )
    assert r.status_code == 200, r.text
    monday = next(
        i for i in _calendar(client, admin)
        if i["date"] == "2026-09-07" and i["start_time"] == "08:00"
    )
    assert monday["doctors"][0]["name"] == "值班医生"  # overwrite restored template doctor


def test_apply_without_overwrite_skips_existing(client, admin, online_doctor):
    payload = {
        "name": "模板A",
        "days": [{"weekday": 1, "start_time": "08:00", "end_time": "12:00",
                  "doctor_ids": [online_doctor["id"]]}],
    }
    tpl = client.post("/api/v1/schedule-templates", headers=admin["headers"], json=payload).json()
    # apply once
    client.post(
        f"/api/v1/schedule-templates/{tpl['id']}/apply",
        headers=admin["headers"],
        json={"start_date": "2026-09-07", "end_date": "2026-09-07", "overwrite": True},
    )
    # apply again without overwrite -> conflict (existing Monday 08:00 slot)
    r = client.post(
        f"/api/v1/schedule-templates/{tpl['id']}/apply",
        headers=admin["headers"],
        json={"start_date": "2026-09-07", "end_date": "2026-09-07", "overwrite": False},
    )
    assert r.status_code == 200, r.text
    assert r.json()["conflicts"] == 1


def test_apply_without_overwrite_doctor_overlap_conflict(client, admin, online_doctor):
    payload = {
        "name": "模板B",
        "days": [{"weekday": 1, "start_time": "09:00", "end_time": "11:00",
                  "doctor_ids": [online_doctor["id"]]}],
    }
    tpl = client.post("/api/v1/schedule-templates", headers=admin["headers"], json=payload).json()
    # seed an existing overlapping slot with the same doctor on the target day
    client.post(
        "/api/v1/schedules/date/2026-09-07/slots", headers=admin["headers"],
        json={"start_time": "08:00", "end_time": "12:00", "doctor_ids": [online_doctor["id"]]},
    )
    r = client.post(
        f"/api/v1/schedule-templates/{tpl['id']}/apply",
        headers=admin["headers"],
        json={"start_date": "2026-09-07", "end_date": "2026-09-07", "overwrite": False},
    )
    assert r.status_code == 200, r.text
    assert r.json()["applied_days"] == 0
    assert r.json()["conflicts"] >= 1


def test_delete_slot_clears(client, admin, online_doctor):
    payload = {
        "name": "模板C",
        "days": [{"weekday": 1, "start_time": "08:00", "end_time": "12:00",
                  "doctor_ids": [online_doctor["id"]]}],
    }
    tpl = client.post("/api/v1/schedule-templates", headers=admin["headers"], json=payload).json()
    client.post(
        f"/api/v1/schedule-templates/{tpl['id']}/apply",
        headers=admin["headers"],
        json={"start_date": "2026-09-07", "end_date": "2026-09-07", "overwrite": True},
    )
    cal = _calendar(client, admin, start="2026-09-07", end="2026-09-07")
    assert len(cal) == 1
    r = client.delete(f"/api/v1/schedules/slots/{cal[0]['id']}", headers=admin["headers"])
    assert r.status_code == 204
    assert len(_calendar(client, admin, start="2026-09-07", end="2026-09-07")) == 0
