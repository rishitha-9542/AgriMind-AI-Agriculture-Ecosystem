"""Integration tests for DPDP Data Consent & Scoped API Keys."""


def test_consent_lifecycle_and_api_key_privilege_escalation_guard(client, make_user, auth_headers):
    farmer = make_user("sec_user@agrimind.test", role_name="farmer", full_name="Sec Farmer")
    headers = auth_headers(farmer["email"], farmer["password"])["headers"]

    c = client.post(
        "/api/v1/security-compliance/consents",
        headers=headers,
        json={"purpose_code": "bank_credit_scoring", "recipient_party": "NABARD Partner Bank"},
    )
    assert c.status_code == 201
    cid = c.get_json()["data"]["id"]

    rev = client.post(f"/api/v1/security-compliance/consents/{cid}/revoke", headers=headers)
    assert rev.status_code == 200
    assert rev.get_json()["data"]["granted"] is False

    # Scope escalation (requesting users:manage as farmer) must be blocked with 403
    bad_key = client.post(
        "/api/v1/security-compliance/api-keys",
        headers=headers,
        json={"label": "Escalation Attempt", "scopes": ["users:manage"]},
    )
    assert bad_key.status_code == 403

    good_key = client.post(
        "/api/v1/security-compliance/api-keys",
        headers=headers,
        json={"label": "IoT Gateway Pull", "scopes": ["iot:read"]},
    )
    assert good_key.status_code == 201
    assert good_key.get_json()["data"]["raw_token_once"].startswith("agm_live_")
