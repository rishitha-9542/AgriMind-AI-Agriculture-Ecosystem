"""Integration tests for Polyhouse & Hydroponics Nutrient Dosing."""


def test_polyhouse_bay_and_hydroponic_vpd_dosing(client, make_user, auth_headers):
    farmer = make_user("poly_user@agrimind.test", role_name="farmer", full_name="Poly Grower")
    headers = auth_headers(farmer["email"], farmer["password"])["headers"]
    farm_id = client.post(
        "/api/v1/farms",
        headers=headers,
        json={"name": "Dutch Hydro Farm", "district": "Pune", "state": "Maharashtra", "total_area_acres": 5},
    ).get_json()["data"]["id"]

    bay = client.post(
        "/api/v1/polyhouse/bays",
        headers=headers,
        json={"farm_id": farm_id, "area_sqm": 2000, "active_crop": "Colored Capsicum", "target_ec_ds_m": 2.4, "target_ph": 5.8},
    )
    assert bay.status_code == 201
    bid = bay.get_json()["data"]["id"]

    dose = client.post(
        "/api/v1/polyhouse/doses",
        headers=headers,
        json={"bay_id": bid, "measured_ec_ds_m": 1.6, "measured_ph": 6.5, "inside_temp_c": 32.0, "inside_rh_pct": 40.0},
    )
    assert dose.status_code == 201
    assert dose.get_json()["data"]["stock_a_b_dose_ml"] > 1000
    assert dose.get_json()["data"]["vpd_kpa"] > 2.0
