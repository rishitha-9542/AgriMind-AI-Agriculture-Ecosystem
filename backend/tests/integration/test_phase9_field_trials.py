"""Tests for RCBD ANOVA Engine & Agronomic Field Trials API."""

from ml.inference.trial_anova_engine import compute_rcbd_anova


def test_rcbd_anova_identifies_winning_treatment_and_lsd():
    obs = [
        {"treatment": "HD-2967", "block": "R1", "yield_value": 4800},
        {"treatment": "HD-2967", "block": "R2", "yield_value": 4950},
        {"treatment": "HD-2967", "block": "R3", "yield_value": 4880},
        {"treatment": "DBW-187", "block": "R1", "yield_value": 5620},
        {"treatment": "DBW-187", "block": "R2", "yield_value": 5740},
        {"treatment": "DBW-187", "block": "R3", "yield_value": 5690},
    ]
    res = compute_rcbd_anova(obs)
    assert res["winning_treatment"] == "DBW-187"
    assert res["statistically_significant_p05"] is True
    assert res["cv_pct"] < 5.0


def test_field_trials_api_workflow(client, make_user, auth_headers):
    farmer = make_user("trial_user@agrimind.test", role_name="farmer", full_name="Trial Lead")
    headers = auth_headers(farmer["email"], farmer["password"])["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=headers,
        json={"name": "Research Farm", "district": "Ludhiana", "state": "Punjab", "total_area_acres": 25},
    ).get_json()["data"]["id"]

    tr = client.post("/api/v1/trials/", headers=headers, json={"farm_id": farm_id, "title": "Wheat Variety RCBD", "crop_name": "Wheat"})
    assert tr.status_code == 201
    trial_id = tr.get_json()["data"]["id"]

    obs_resp = client.post(
        f"/api/v1/trials/{trial_id}/observations",
        headers=headers,
        json={
            "observations": [
                {"treatment": "VarA", "block": "B1", "yield_value": 4400},
                {"treatment": "VarA", "block": "B2", "yield_value": 4450},
                {"treatment": "VarB", "block": "B1", "yield_value": 5300},
                {"treatment": "VarB", "block": "B2", "yield_value": 5420},
            ]
        },
    )
    assert obs_resp.status_code == 201

    anova = client.post(f"/api/v1/trials/{trial_id}/anova", headers=headers)
    assert anova.status_code == 200
    assert anova.get_json()["data"]["winning_treatment"] == "VarB"
