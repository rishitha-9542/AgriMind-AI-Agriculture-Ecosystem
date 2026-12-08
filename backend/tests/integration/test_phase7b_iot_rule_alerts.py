"""Integration tests for Phase 7B PR #68: Persistent IoT Rule Alert Incidents & Triage."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_iot_rule_alert_event_creation_cooldown_and_triage(client, make_user, auth_headers):
    make_user("alert7b.farmer@farm.test", role_name="farmer")
    make_user("alert7b.other@farm.test", role_name="farmer")
    hdr = auth_headers("alert7b.farmer@farm.test")["headers"]
    other_hdr = auth_headers("alert7b.other@farm.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "Alert Ridge", "district": "Pune", "state": "Maharashtra", "total_area_acres": 10.0},
    ).get_json()["data"]["id"]

    dev_id = client.post(
        "/api/v1/iot/devices",
        headers=hdr,
        json={"farm_id": farm_id, "device_uid": "AGRI-ALR-01", "name": "Moisture Node A1", "device_type": "soil_moisture"},
    ).get_json()["data"]["id"]

    assert (
        client.post(
            "/api/v1/iot/rules",
            headers=hdr,
            json={
                "farm_id": farm_id,
                "device_id": dev_id,
                "name": "Low Soil Moisture Alert",
                "metric_key": "soil_moisture_pct",
                "operator": "lt",
                "threshold_min": 30.0,
                "severity": "critical",
                "cooldown_minutes": 60,
            },
        ).status_code
        == 201
    )

    # First breach creates persistent open incident; second immediate breach stays within cooldown
    assert client.post("/api/v1/iot/telemetry", headers=hdr, json={"device_id": dev_id, "soil_moisture_pct": 18.0}).status_code == 201
    assert client.post("/api/v1/iot/telemetry", headers=hdr, json={"device_id": dev_id, "soil_moisture_pct": 17.5}).status_code == 201

    alerts_res = client.get(f"/api/v1/iot/rule-alerts?farm_id={farm_id}", headers=hdr)
    assert alerts_res.status_code == 200
    items = alerts_res.get_json()["data"]["items"]
    assert len(items) == 1
    alert_id = items[0]["id"]
    assert items[0]["status"] == "open"
    assert items[0]["severity"] == "critical"

    # Other farmer blocked
    assert client.post(f"/api/v1/iot/rule-alerts/{alert_id}/status", headers=other_hdr, json={"status": "resolved"}).status_code == 403

    ack = client.post(f"/api/v1/iot/rule-alerts/{alert_id}/status", headers=hdr, json={"status": "acknowledged"})
    assert ack.status_code == 200
    assert ack.get_json()["data"]["status"] == "acknowledged"

    resv = client.post(f"/api/v1/iot/rule-alerts/{alert_id}/status", headers=hdr, json={"status": "resolved"})
    assert resv.status_code == 200
    assert resv.get_json()["data"]["status"] == "resolved"


def test_migration_0055_upgrade_downgrade(tmp_path, monkeypatch):
    from agrimind import create_app

    db_file = tmp_path / "mig_0055.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    with isolated_app.app_context():
        command.upgrade(cfg, "20261208_0055")
        assert "iot_rule_alert_events" in set(inspect(create_engine(db_url)).get_table_names())

        command.downgrade(cfg, "20261208_0054")
        assert "iot_rule_alert_events" not in set(inspect(create_engine(db_url)).get_table_names())

        command.upgrade(cfg, "20261208_0055")
        assert "iot_rule_alert_events" in set(inspect(create_engine(db_url)).get_table_names())
