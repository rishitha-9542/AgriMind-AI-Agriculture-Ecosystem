"""Integration tests for Phase 6 IoT Device Registry, Hardware Webhook Ingestion & Alert Rules."""

from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect


def test_iot_device_provisioning_webhook_ingest_rules_and_isolation(client, make_user, auth_headers):
    farmer_a = make_user("farmer_a@iot.test", role_name="farmer")
    make_user("farmer_b@iot.test", role_name="farmer")

    hdr_a = auth_headers("farmer_a@iot.test")["headers"]
    hdr_b = auth_headers("farmer_b@iot.test")["headers"]

    farm_resp = client.post(
        "/api/v1/farms",
        headers=hdr_a,
        json={"name": "IoT Test Farm", "district": "Nashik", "state": "Maharashtra", "total_area_acres": 10.0},
    )
    assert farm_resp.status_code == 201
    farm_id = farm_resp.get_json()["data"]["id"]

    # Register IoT device -> one-time raw api_key returned
    dev_resp = client.post(
        "/api/v1/iot/devices",
        headers=hdr_a,
        json={
            "farm_id": farm_id,
            "device_uid": "NODE-NASHIK-01",
            "name": "Vineyard Moisture Probe 1",
            "device_type": "soil_moisture",
            "calibration_offset": 1.5,
        },
    )
    assert dev_resp.status_code == 201
    device = dev_resp.get_json()["data"]
    assert device["registered_by_id"] == farmer_a["id"]
    raw_key = device["api_key"]
    assert raw_key.startswith("agm_dev_")

    # Cross-farm isolation check: Farmer B cannot read Farmer A's device
    assert client.get(f"/api/v1/iot/devices/{device['id']}", headers=hdr_b).status_code == 403

    # Add threshold rule (< 22% moisture triggers critical alert)
    rule_resp = client.post(
        "/api/v1/iot/rules",
        headers=hdr_a,
        json={
            "farm_id": farm_id,
            "device_id": device["id"],
            "name": "Severe Dry Stress",
            "metric_key": "soil_moisture_pct",
            "operator": "lt",
            "threshold_min": 22.0,
            "severity": "critical",
        },
    )
    assert rule_resp.status_code == 201

    # Invalid hardware API key must fail with 401
    bad_ingest = client.post(
        "/api/v1/iot/ingest",
        headers={"X-Device-Key": "wrong_key"},
        json={"device_uid": "NODE-NASHIK-01", "soil_moisture_pct": 40.0},
    )
    assert bad_ingest.status_code == 401

    # Valid hardware key ingestion applies calibration offset (+1.5) cleanly
    ok_ingest = client.post(
        "/api/v1/iot/ingest",
        headers={"X-Device-Key": raw_key},
        json={
            "device_uid": "NODE-NASHIK-01",
            "soil_moisture_pct": 40.0,
            "soil_temp_c": 23.0,
            "battery_pct": 94.0,
            "rssi_dbm": -65,
        },
    )
    assert ok_ingest.status_code == 201
    r1 = ok_ingest.get_json()["data"]
    assert r1["soil_moisture_pct"] == 41.5
    assert r1["is_anomaly"] is False

    # Low moisture triggers rule & anomaly detection
    dry_ingest = client.post(
        "/api/v1/iot/telemetry",
        headers=hdr_a,
        json={"device_id": device["id"], "soil_moisture_pct": 12.0, "battery_pct": 14.0},
    )
    assert dry_ingest.status_code == 201
    r2 = dry_ingest.get_json()["data"]
    assert r2["is_anomaly"] is True
    assert "Severe Dry Stress" in r2["anomaly_reason"]
    assert "Low device battery" in r2["anomaly_reason"]
    assert len(r2["triggered_rules"]) == 1

    # Device analytics & CSV export
    analytics = client.get(f"/api/v1/iot/devices/{device['id']}/analytics", headers=hdr_a)
    assert analytics.status_code == 200
    adata = analytics.get_json()["data"]
    assert adata["sample_count"] == 2
    assert adata["anomaly_count"] == 1

    csv_resp = client.get(f"/api/v1/iot/readings/export.csv?device_id={device['id']}", headers=hdr_a)
    assert csv_resp.status_code == 200
    assert "NODE-NASHIK-01" in csv_resp.get_data(as_text=True)

    # Key rotation invalidates old key
    rot_resp = client.post(f"/api/v1/iot/devices/{device['id']}/rotate-key", headers=hdr_a)
    assert rot_resp.status_code == 200
    assert client.post(
        "/api/v1/iot/ingest",
        headers={"X-Device-Key": raw_key},
        json={"device_uid": "NODE-NASHIK-01", "soil_moisture_pct": 30.0},
    ).status_code == 401


def test_iot_migration_0029_reversible(tmp_path, monkeypatch):
    from sqlalchemy import create_engine
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_iot.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        eng = create_engine(db_url)
        command.upgrade(cfg, "20261208_0029")
        tables = set(inspect(eng).get_table_names())
        assert {"iot_devices", "iot_sensor_readings", "iot_alert_rules"}.issubset(tables)

        command.downgrade(cfg, "20261207_0028")
        tables_after = set(inspect(eng).get_table_names())
        assert not ({"iot_devices", "iot_sensor_readings", "iot_alert_rules"} & tables_after)

        command.upgrade(cfg, "head")
        eng.dispose()
        db.session.remove()
