"""Integration tests for Solar Pump Arrays, Aquifer Drawdown & Net Metering."""


def test_solar_aquifer_and_net_metering_workflow(client, make_user, auth_headers):
    farmer = make_user("solar_user@agrimind.test", role_name="farmer", full_name="Solar Grower")
    headers = auth_headers(farmer["email"], farmer["password"])["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=headers,
        json={"name": "SunWater Farm", "district": "Jodhpur", "state": "Rajasthan", "total_area_acres": 18},
    ).get_json()["data"]["id"]

    arr = client.post(
        "/api/v1/energy/arrays",
        headers=headers,
        json={"farm_id": farm_id, "rated_kwp": 7.5, "pump_hp": 5.0, "borewell_depth_m": 80.0},
    )
    assert arr.status_code == 201
    arr_id = arr.get_json()["data"]["id"]

    aq = client.post(
        "/api/v1/energy/aquifer-logs",
        headers=headers,
        json={"array_id": arr_id, "static_water_level_m": 28.0, "pumping_water_level_m": 36.0, "extraction_m3": 120.0, "estimated_recharge_m3": 95.0},
    )
    assert aq.status_code == 201
    assert aq.get_json()["data"]["drawdown_m"] == 8.0

    nm = client.post(
        "/api/v1/energy/net-metering",
        headers=headers,
        json={"array_id": arr_id, "generated_kwh": 42.0, "self_consumed_kwh": 22.0},
    )
    assert nm.status_code == 201
    assert nm.get_json()["data"]["exported_kwh"] == 20.0
    assert nm.get_json()["data"]["feed_in_revenue_inr"] > 60.0
