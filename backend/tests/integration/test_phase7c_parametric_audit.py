"""Integration tests for Phase 7C PR #80: Farm-Wide Parametric Crop Insurance Trigger Audit."""


def test_farm_parametric_insurance_audit_and_auto_claim(client, make_user, auth_headers):
    make_user("ins7c.owner@farm.test", role_name="farmer")
    make_user("ins7c.intruder@farm.test", role_name="farmer")
    hdr = auth_headers("ins7c.owner@farm.test")["headers"]
    other_hdr = auth_headers("ins7c.intruder@farm.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "Parbhani Rainfed Farm", "district": "Parbhani", "state": "Maharashtra", "total_area_acres": 9.0},
    ).get_json()["data"]["id"]

    pol_res = client.post(
        "/api/v1/finance/insurance/policies",
        headers=hdr,
        json={
            "farm_id": farm_id,
            "insurer_name": "AIC India",
            "scheme_name": "PMFBY Parametric",
            "crop_name": "Cotton",
            "sum_insured": 150000.0,
            "premium_amount": 7500.0,
            "farmer_premium_share": 2500.0,
            "threshold_rainfall_deficit_pct": 30.0,
            "start_date": "2026-11-01",
            "end_date": "2027-03-31",
        },
    )
    assert pol_res.status_code == 201

    # Inject dry spell weather observation (0 mm rainfall -> 100% deficit vs 20mm norm)
    assert (
        client.post(
            "/api/v1/weather/observations",
            headers=hdr,
            json={
                "farm_id": farm_id,
                "observed_date": "2026-12-05",
                "temp_min_c": 18.0,
                "temp_max_c": 37.5,
                "humidity_pct": 32.0,
                "rainfall_mm": 0.0,
            },
        ).status_code
        == 201
    )

    # RBAC check
    assert (
        client.post(
            f"/api/v1/finance/insurance/farms/{farm_id}/parametric-audit",
            headers=other_hdr,
            json={"auto_file_claims": True},
        ).status_code
        == 403
    )

    audit = client.post(
        f"/api/v1/finance/insurance/farms/{farm_id}/parametric-audit",
        headers=hdr,
        json={"auto_file_claims": True},
    )
    assert audit.status_code == 200
    d = audit.get_json()["data"]
    assert d["policies_scanned"] == 1
    assert d["triggered_count"] == 1
    assert len(d["auto_filed_claims"]) == 1
    assert d["results"][0]["parametric_trigger_met"] is True
    assert d["results"][0]["computed_rainfall_deficit_pct"] >= 30.0

    # Re-running does not duplicate already submitted claim
    audit_again = client.post(
        f"/api/v1/finance/insurance/farms/{farm_id}/parametric-audit",
        headers=hdr,
        json={"auto_file_claims": True},
    )
    assert audit_again.status_code == 200
    assert len(audit_again.get_json()["data"]["auto_filed_claims"]) == 0
