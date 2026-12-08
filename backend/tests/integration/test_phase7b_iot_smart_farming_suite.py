"""Phase 7B End-to-End Smart Farming & IoT Integration Suite (PRs #66-#74)."""

from scripts.verify_mysql_schema import EXPECTED_CORE_TABLES


def test_phase7b_expected_core_tables_parity():
    assert len(EXPECTED_CORE_TABLES) == 109
    for tbl in (
        "iot_device_calibration_logs",
        "iot_rule_alert_events",
        "pump_energy_telemetry",
        "microclimate_threshold_events",
        "precision_application_logs",
        "fertigation_recipe_runs",
        "iot_edge_gateway_syncs",
    ):
        assert tbl in EXPECTED_CORE_TABLES


def test_phase7b_closed_loop_smart_farming_workflow(client, make_user, auth_headers):
    make_user("suite7b.farmer@farm.test", role_name="farmer")
    hdr = auth_headers("suite7b.farmer@farm.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "SmartSuite Valley", "district": "Nashik", "state": "Maharashtra", "total_area_acres": 15.0},
    ).get_json()["data"]["id"]
    plot_id = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=hdr,
        json={"name": "Precision Block B", "area_acres": 4.0, "soil_type": "Loamy", "irrigation_type": "Drip", "current_crop": "tomato"},
    ).get_json()["data"]["id"]

    # 1. Register IoT probe + calibrate + set threshold alert rule
    dev = client.post(
        "/api/v1/iot/devices",
        headers=hdr,
        json={"farm_id": farm_id, "plot_id": plot_id, "device_uid": "SUITE-7B-NODE", "name": "Drip Probe B", "device_type": "soil_moisture"},
    ).get_json()["data"]
    dev_id = dev["id"]

    assert client.post(f"/api/v1/iot/devices/{dev_id}/calibrations", headers=hdr, json={"reference_reading": 20.0, "measured_reading": 18.0}).status_code == 201
    assert client.post(
        "/api/v1/iot/rules",
        headers=hdr,
        json={"farm_id": farm_id, "device_id": dev_id, "name": "Dry Drip Alert", "metric_key": "soil_moisture_pct", "operator": "lt", "threshold_min": 25.0, "severity": "critical"},
    ).status_code == 201

    # 2. Edge gateway store-and-forward batch triggers dry alert incident & updates fleet health
    gw = client.post(
        "/api/v1/iot/gateways/sync",
        headers=hdr,
        json={
            "farm_id": farm_id,
            "gateway_uid": "GW-SUITE-01",
            "sync_batch_uid": "BATCH-7B-SUITE-01",
            "packets": [{"device_uid": "SUITE-7B-NODE", "soil_moisture_pct": 19.0, "soil_ec_ds_m": 1.85, "air_temp_c": 41.5, "rssi_dbm": -74}],
        },
    )
    assert gw.status_code == 201
    assert gw.get_json()["data"]["packets_ingested"] == 1
    assert client.get(f"/api/v1/iot/rule-alerts?farm_id={farm_id}", headers=hdr).get_json()["data"]["items"]

    # 3. Heatwave microclimate scan + Smart ET0 irrigation sync + Pump run + Fertigation batch
    ext = client.post(f"/api/v1/weather/farms/{farm_id}/extremes-scan", headers=hdr)
    assert ext.status_code == 200
    assert any(e["hazard_kind"] == "heatwave" for e in ext.get_json()["data"]["events"])

    smart_adj = client.post("/api/v1/irrigation/smart-adjust", headers=hdr, json={"plot_id": plot_id})
    assert smart_adj.status_code == 200
    assert smart_adj.get_json()["data"]["decision"] == "boost_deficit"

    pump = client.post(
        "/api/v1/irrigation/pump-telemetry",
        headers=hdr,
        json={"farm_id": farm_id, "plot_id": plot_id, "pump_name": "Solar Drip Pump", "energy_source": "solar", "runtime_minutes": 40, "power_kw": 3.0, "water_pumped_liters": 5000},
    )
    assert pump.status_code == 201

    fert = client.post(
        "/api/v1/irrigation/fertigation-runs",
        headers=hdr,
        json={"plot_id": plot_id, "recipe_name": "Tomato Flowering Blend", "target_ec_ds_m": 1.8, "target_ph": 6.2, "tank_volume_liters": 800},
    )
    assert fert.status_code == 201
    assert fert.get_json()["data"]["ec_deviation_status"] == "optimal"

    # 4. GeoZone + VRA generation + closed-loop as-applied log
    assert client.post(
        "/api/v1/precision/zones",
        headers=hdr,
        json={"plot_id": plot_id, "zone_code": "ZB-1", "zone_name": "North Zone", "ndvi_score": 0.45, "geojson_polygon": {"type": "Polygon", "coordinates": [[[73.78, 19.99], [73.782, 19.99], [73.782, 19.992], [73.78, 19.992], [73.78, 19.99]]]}},
    ).status_code == 201
    vra = client.post(f"/api/v1/precision/plots/{plot_id}/vra/generate", headers=hdr).get_json()["data"]
    rx_id = vra["items"][0]["id"]
    qty = vra["items"][0]["total_quantity_required"]
    app_log = client.post(f"/api/v1/precision/prescriptions/{rx_id}/applications", headers=hdr, json={"actual_quantity": qty})
    assert app_log.status_code == 201
    assert app_log.get_json()["data"]["gps_track_status"] == "verified"
