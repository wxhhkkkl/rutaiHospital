"""Contract tests: audit log query (contracts/api.md §审计). T056."""
import pytest

pytestmark = pytest.mark.contract


def test_audit_view_requires_permission(client, masked_user):
    r = client.get("/api/v1/audit-logs", headers=masked_user["headers"])
    assert r.status_code == 403  # masked user lacks audit.view (FR-018)


def test_admin_can_query_audit_logs(client, admin):
    r = client.get("/api/v1/audit-logs", headers=admin["headers"])
    assert r.status_code == 200, r.text
    assert "items" in r.json()


def test_operations_generate_audit_records(client, admin):
    client.post(
        "/api/v1/roles",
        headers=admin["headers"],
        json={"name": "门诊医生", "code": "doctor", "description": None, "data_visibility_level": "masked", "permission_codes": ["patient.view"]},
    )
    r = client.get("/api/v1/audit-logs", headers=admin["headers"], params={"module": "role"})
    assert r.status_code == 200
    assert r.json()["total"] >= 1
    assert r.json()["items"][0]["module"] == "role"


def test_audit_records_readonly_no_write_api(client, admin):
    # no endpoint exists to modify/delete audit records (FR-013)
    r = client.patch("/api/v1/audit-logs/1", headers=admin["headers"], json={"module": "x"})
    assert r.status_code in (404, 405)
    r = client.delete("/api/v1/audit-logs/1", headers=admin["headers"])
    assert r.status_code in (404, 405)


def test_audit_filter_by_actor(client, admin):
    client.post(
        "/api/v1/roles",
        headers=admin["headers"],
        json={"name": "门诊医生", "code": "doctor", "description": None, "data_visibility_level": "masked", "permission_codes": ["patient.view"]},
    )
    me = client.get("/api/v1/auth/me", headers=admin["headers"]).json()
    r = client.get("/api/v1/audit-logs", headers=admin["headers"], params={"actor_id": me["id"]})
    assert r.status_code == 200
    assert r.json()["total"] >= 1
