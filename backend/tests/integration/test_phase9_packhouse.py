"""Integration tests for Cold-Chain Packhouse & Q10 FEFO dispatch endpoints."""


def test_packhouse_precooling_kinetics_and_fefo_dispatch(client, make_user, auth_headers):
    farmer = make_user("packhouse_user@agrimind.test", role_name="farmer", full_name="Packhouse Ops")
    headers = auth_headers(farmer["email"], farmer["password"])["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=headers,
        json={"name": "FreshCool Estate", "district": "Nashik", "state": "Maharashtra", "total_area_acres": 12},
    ).get_json()["data"]["id"]

    fac_resp = client.post(
        "/api/v1/packhouse/facilities",
        headers=headers,
        json={"farm_id": farm_id, "name": "NH-3 Packhouse", "capacity_tonnes": 120},
    )
    assert fac_resp.status_code == 201
    fac_id = fac_resp.get_json()["data"]["id"]

    b_resp = client.post(
        "/api/v1/packhouse/batches",
        headers=headers,
        json={"facility_id": fac_id, "commodity": "tomato", "mass_tonnes": 8.0, "pulp_entry_temp_c": 26.0},
    )
    assert b_resp.status_code == 201
    batch_id = b_resp.get_json()["data"]["id"]

    t_resp = client.post(
        "/api/v1/packhouse/telemetry",
        headers=headers,
        json={"facility_id": fac_id, "batch_id": batch_id, "hourly_temps_c": [24.0] * 48},
    )
    assert t_resp.status_code == 201
    assert t_resp.get_json()["data"]["kinetics"]["heat_excursion_hours"] == 48

    d_resp = client.post(
        f"/api/v1/packhouse/batches/{batch_id}/dispatch",
        headers=headers,
        json={"buyer_destination": "Mumbai APMC Cold Hub"},
    )
    assert d_resp.status_code == 201
    assert d_resp.get_json()["data"]["fefo_rank_score"] > 0
