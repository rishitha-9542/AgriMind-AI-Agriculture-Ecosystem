"""Integration tests for Observability, OpenAPI 3.1 and Audit Merkle endpoints."""


def test_observability_openapi_query_profile_and_audit_merkle(client, make_user, auth_headers):
    admin = make_user("obs_admin@agrimind.test", role_name="admin", full_name="Obs Admin")
    headers = auth_headers(admin["email"], admin["password"])["headers"]

    oa = client.get("/api/v1/observability/openapi.json", headers=headers)
    assert oa.status_code == 200
    spec = oa.get_json()
    assert spec["openapi"] == "3.1.0"
    assert len(spec["paths"]) >= 50

    qp = client.get("/api/v1/observability/query-profile", headers=headers)
    assert qp.status_code == 200

    mk = client.get("/api/v1/observability/audit-merkle", headers=headers)
    assert mk.status_code == 200
    assert mk.get_json()["data"]["chain_verification"]["valid"] is True
    assert len(mk.get_json()["data"]["merkle_root_sha256"]) == 64
