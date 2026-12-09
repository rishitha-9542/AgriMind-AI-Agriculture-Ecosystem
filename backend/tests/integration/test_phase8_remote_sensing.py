"""Integration tests for Satellite & Drone Remote Sensing endpoints."""


def test_remote_sensing_pass_spectral_phenology_and_drone_workflow(client, make_user, auth_headers):
    farmer = make_user("rs_farmer@agrimind.test", role_name="farmer", full_name="RS Farmer")
    headers = auth_headers(farmer["email"], farmer["password"])["headers"]

    f_resp = client.post(
        "/api/v1/farms",
        headers=headers,
        json={"name": "SkyView Farm", "district": "Nashik", "state": "Maharashtra", "total_area_acres": 20},
    )
    assert f_resp.status_code == 201
    farm_id = f_resp.get_json()["data"]["id"]

    p_resp = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=headers,
        json={"name": "North Block", "area_acres": 8, "soil_type": "Alluvial", "irrigation_type": "Drip", "current_crop": "Wheat"},
    )
    assert p_resp.status_code == 201
    plot_id = p_resp.get_json()["data"]["id"]

    sat_resp = client.post(
        "/api/v1/remote-sensing/passes",
        headers=headers,
        json={"farm_id": farm_id, "tile_id": "T43QFA", "cloud_cover_pct": 8.0},
    )
    assert sat_resp.status_code == 201
    pass_id = sat_resp.get_json()["data"]["id"]

    for das, nir in [(20, 0.36), (45, 0.54)]:
        ing = client.post(
            "/api/v1/remote-sensing/indices/ingest",
            headers=headers,
            json={
                "plot_id": plot_id,
                "pass_id": pass_id,
                "days_after_sowing": das,
                "pixels": [
                    {"cell_id": "c1", "red": 0.05, "green": 0.08, "blue": 0.03, "nir": nir},
                    {"cell_id": "c2", "red": 0.06, "green": 0.09, "blue": 0.04, "nir": nir + 0.04},
                ],
            },
        )
        assert ing.status_code == 201

    pheno = client.get(f"/api/v1/remote-sensing/plots/{plot_id}/phenology", headers=headers)
    assert pheno.status_code == 200
    assert pheno.get_json()["data"]["peak_das"] == 45

    uav = client.post(
        "/api/v1/remote-sensing/drone-flights",
        headers=headers,
        json={"plot_id": plot_id, "mission_type": "multispectral_survey", "scheduled_date": "2026-12-15"},
    )
    assert uav.status_code == 201
    flight_id = uav.get_json()["data"]["id"]

    tr = client.post(
        f"/api/v1/remote-sensing/drone-flights/{flight_id}/transition",
        headers=headers,
        json={"status": "completed"},
    )
    assert tr.status_code == 200
    assert tr.get_json()["data"]["status"] == "completed"
