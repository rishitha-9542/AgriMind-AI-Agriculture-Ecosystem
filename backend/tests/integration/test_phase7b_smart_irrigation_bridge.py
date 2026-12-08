"""Integration tests for Phase 7B PR #69: Smart IoT + Weather Evapotranspiration Irrigation Bridge."""


def test_smart_irrigation_sensor_weather_bridge_and_schedule_adjust(client, make_user, auth_headers):
    make_user("smart7b.farmer@farm.test", role_name="farmer")
    make_user("smart7b.other@farm.test", role_name="farmer")
    hdr = auth_headers("smart7b.farmer@farm.test")["headers"]
    other_hdr = auth_headers("smart7b.other@farm.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "ET0 Smart Farm", "district": "Nashik", "state": "Maharashtra", "total_area_acres": 10.0},
    ).get_json()["data"]["id"]
    plot_id = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=hdr,
        json={"name": "Drip Chili Block", "area_acres": 3.0, "soil_type": "Loamy", "irrigation_type": "Drip", "current_crop": "tomato"},
    ).get_json()["data"]["id"]

    # Register IoT sensor & ingest critical dry soil reading (<25%) + dry weather
    dev_id = client.post(
        "/api/v1/iot/devices",
        headers=hdr,
        json={"farm_id": farm_id, "plot_id": plot_id, "device_uid": "SMART-ET-01", "name": "Drip Probe", "device_type": "soil_moisture"},
    ).get_json()["data"]["id"]
    assert client.post("/api/v1/iot/telemetry", headers=hdr, json={"device_id": dev_id, "soil_moisture_pct": 18.0, "humidity_pct": 42.0}).status_code == 201
    assert (
        client.post(
            "/api/v1/weather/observations",
            headers=hdr,
            json={"farm_id": farm_id, "observed_date": "2026-12-08", "temp_min_c": 18.0, "temp_max_c": 34.0, "humidity_pct": 45.0, "rainfall_mm": 0.0},
        ).status_code
        == 201
    )

    sched_id = client.post(
        "/api/v1/irrigation/schedules",
        headers=hdr,
        json={"plot_id": plot_id, "title": "Chili Drip Cycle", "crop_name": "tomato", "irrigation_method": "Drip", "frequency": "every_3_days", "start_date": "2026-12-08", "duration_minutes": 45, "planned_liters": 2500},
    ).get_json()["data"]["id"]

    # Unauthorized blocked
    assert client.post("/api/v1/irrigation/smart-adjust", headers=other_hdr, json={"plot_id": plot_id}).status_code == 403

    res = client.post(
        "/api/v1/irrigation/smart-adjust",
        headers=hdr,
        json={"plot_id": plot_id, "apply_to_schedule_id": sched_id},
    )
    assert res.status_code == 200
    data = res.get_json()["data"]
    assert data["decision"] == "boost_deficit"
    assert data["telemetry_used"]["soil_moisture_pct"] == 18.0
    assert data["schedule_updated"]["planned_liters"] == data["water_requirement"]["recommended_liters_per_event"]
