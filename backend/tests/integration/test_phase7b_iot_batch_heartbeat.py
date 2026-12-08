"""Integration tests for Phase 7B PR #66: IoT Batch Telemetry Ingestion & Fleet Heartbeat Sweep."""

from datetime import timedelta

from agrimind.extensions import db
from agrimind.models.base import utcnow
from agrimind.models.iot import IotDevice


def test_iot_batch_ingestion_fleet_health_and_heartbeat_sweep(client, make_user, auth_headers):
    make_user("iot7b.farmer@farm.test", role_name="farmer")
    make_user("iot7b.other@farm.test", role_name="farmer")
    hdr = auth_headers("iot7b.farmer@farm.test")["headers"]
    other_hdr = auth_headers("iot7b.other@farm.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "Smart Sensor Acres", "district": "Nashik", "state": "Maharashtra", "total_area_acres": 14.0},
    ).get_json()["data"]["id"]

    reg = client.post(
        "/api/v1/iot/devices",
        headers=hdr,
        json={
            "farm_id": farm_id,
            "device_uid": "AGRI-BATCH-01",
            "name": "Batch Probe Alpha",
            "device_type": "soil_moisture",
            "sampling_interval_sec": 300,
        },
    )
    assert reg.status_code == 201
    dev_data = reg.get_json()["data"]
    dev_id = dev_data["id"]
    raw_key = dev_data["api_key"]

    # 1. Hardware webhook batch ingest (3 readings, 1 out-of-range anomaly)
    hw_batch = client.post(
        "/api/v1/iot/ingest/batch",
        headers={"X-Device-Key": raw_key},
        json={
            "device_uid": "AGRI-BATCH-01",
            "packets": [
                {"soil_moisture_pct": 44.0, "battery_pct": 88.0, "rssi_dbm": -70},
                {"soil_moisture_pct": 45.2, "battery_pct": 87.5, "rssi_dbm": -71},
                {"soil_moisture_pct": 112.0, "battery_pct": 15.0, "rssi_dbm": -92},
            ],
        },
    )
    assert hw_batch.status_code == 201
    hb_data = hw_batch.get_json()["data"]
    assert hb_data["ingested_count"] == 3
    assert hb_data["anomaly_count"] >= 1

    # 2. Fleet health reflects weak signal + low battery
    fh = client.get(f"/api/v1/iot/devices/fleet-health?farm_id={farm_id}", headers=hdr)
    assert fh.status_code == 200
    fhd = fh.get_json()["data"]
    assert fhd["total_devices"] == 1
    assert fhd["low_battery_count"] == 1
    assert fhd["weak_signal_count"] == 1

    # 3. Age last_seen_at past sampling_interval_sec * 3 and trigger heartbeat sweep
    with client.application.app_context():
        dev = db.session.get(IotDevice, dev_id)
        dev.last_seen_at = utcnow() - timedelta(minutes=30)
        db.session.commit()

    sweep = client.post("/api/v1/iot/devices/heartbeat-sweep", headers=hdr, json={"farm_id": farm_id})
    assert sweep.status_code == 200
    sw_data = sweep.get_json()["data"]
    assert sw_data["marked_offline_count"] == 1
    assert "AGRI-BATCH-01" in sw_data["offline_device_uids"]

    # Unauthorized user blocked
    assert client.get(f"/api/v1/iot/devices/fleet-health?farm_id={farm_id}", headers=other_hdr).status_code == 403
