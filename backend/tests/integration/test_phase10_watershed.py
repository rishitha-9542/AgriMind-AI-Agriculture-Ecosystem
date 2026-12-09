"""Integration tests for Watershed Conservation & Agroforestry Tree Stands."""


def test_watershed_runoff_harvest_and_agroforestry_co2(client, make_user, auth_headers):
    farmer = make_user("ws_user@agrimind.test", role_name="farmer", full_name="Watershed Farmer")
    headers = auth_headers(farmer["email"], farmer["password"])["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=headers,
        json={"name": "GreenCatchment Farm", "district": "Solapur", "state": "Maharashtra", "total_area_acres": 20},
    ).get_json()["data"]["id"]

    st = client.post(
        "/api/v1/watershed/structures",
        headers=headers,
        json={"farm_id": farm_id, "capacity_m3": 2500, "current_storage_m3": 400, "catchment_area_ha": 4.0},
    )
    assert st.status_code == 201
    st_id = st.get_json()["data"]["id"]

    runoff = client.post(f"/api/v1/watershed/structures/{st_id}/harvest-runoff", headers=headers, json={"rainfall_mm": 40})
    assert runoff.status_code == 200
    assert runoff.get_json()["data"]["harvested_m3"] == 400.0

    af = client.post(
        "/api/v1/watershed/agroforestry",
        headers=headers,
        json={"farm_id": farm_id, "species_name": "Melia dubia", "tree_count": 200, "survival_pct": 90},
    )
    assert af.status_code == 201
    assert af.get_json()["data"]["annual_co2_sequestration_tonnes"] > 3.5
