"""Integration tests for Phase 6 IoT Field Automation & Irrigation Execution Bridge."""

from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_iot_automation_trigger_auto_irrigates_plot_and_respects_cooldown(client, make_user, auth_headers):
    make_user("auto.farmer@iot.test", role_name="farmer")
    hdr = auth_headers("auto.farmer@iot.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "Auto Farm", "district": "Pune", "state": "Maharashtra", "total_area_acres": 8.0},
    ).get_json()["data"]["id"]

    plot_id = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=hdr,
        json={
            "name": "Plot Alpha",
            "area_acres": 4.0,
            "soil_type": "Loamy",
            "irrigation_type": "Drip",
            "current_crop": "Tomato",
        },
    ).get_json()["data"]["id"]

    dev_id = client.post(
        "/api/v1/iot/devices",
        headers=hdr,
        json={
            "farm_id": farm_id,
            "plot_id": plot_id,
            "device_uid": "AUTO-PROBE-1",
            "name": "Tomato Plot Moisture Node",
            "device_type": "soil_moisture",
        },
    ).get_json()["data"]["id"]

    # Create auto_irrigate trigger when soil_moisture_pct < 30
    trig_resp = client.post(
        "/api/v1/iot/automations",
        headers=hdr,
        json={
            "farm_id": farm_id,
            "plot_id": plot_id,
            "device_id": dev_id,
            "name": "Tomato Drip Pulse",
            "trigger_metric": "soil_moisture_pct",
            "operator": "lt",
            "threshold_value": 30.0,
            "action_type": "auto_irrigate",
            "water_source": "drip_tank",
            "action_duration_minutes": 40,
            "action_volume_liters": 800.0,
            "cooldown_minutes": 60,
        },
    )
    assert trig_resp.status_code == 201
    trigger_id = trig_resp.get_json()["data"]["id"]

    # Ingest dry reading -> must fire auto_irrigate and create a real WaterConsumptionLog
    ingest1 = client.post(
        "/api/v1/iot/telemetry",
        headers=hdr,
        json={"device_id": dev_id, "soil_moisture_pct": 21.5},
    )
    assert ingest1.status_code == 201
    execs1 = ingest1.get_json()["data"]["automation_executions"]
    assert len(execs1) == 1
    assert execs1[0]["status"] == "executed"
    assert execs1[0]["water_dispatched_liters"] == 800.0
    assert execs1[0]["water_log_id"] is not None

    # Confirm water log actually landed in Phase 3 water logs module!
    water_logs = client.get(f"/api/v1/irrigation/logs?farm_id={farm_id}", headers=hdr).get_json()["data"]["items"]
    assert len(water_logs) == 1
    assert water_logs[0]["log_code"].startswith("IOT-")
    assert water_logs[0]["volume_liters"] == 800.0

    # Immediate second dry reading -> must record skipped_cooldown without double-watering
    ingest2 = client.post(
        "/api/v1/iot/telemetry",
        headers=hdr,
        json={"device_id": dev_id, "soil_moisture_pct": 20.0},
    )
    assert ingest2.status_code == 201
    execs2 = ingest2.get_json()["data"]["automation_executions"]
    assert len(execs2) == 1
    assert execs2[0]["status"] == "skipped_cooldown"

    # Dry-run simulation endpoint
    sim = client.post(f"/api/v1/iot/automations/{trigger_id}/simulate", headers=hdr)
    assert sim.status_code == 200
    assert sim.get_json()["data"]["would_fire"] is True
    assert sim.get_json()["data"]["simulation_execution"]["status"] == "dry_run"

    summary = client.get(f"/api/v1/iot/automations/summary?farm_id={farm_id}", headers=hdr).get_json()["data"]
    assert summary["executed_actions"] == 1
    assert summary["cooldown_skips"] == 1
    assert summary["automated_water_liters"] == 800.0


def test_iot_automation_migration_0030_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0030.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        eng = create_engine(db_url)
        command.upgrade(cfg, "20261208_0030")
        assert {"iot_automation_triggers", "iot_automation_executions"}.issubset(set(inspect(eng).get_table_names()))

        command.downgrade(cfg, "20261208_0029")
        down_tables = set(inspect(eng).get_table_names())
        assert "iot_automation_executions" not in down_tables
        assert "iot_devices" in down_tables

        command.upgrade(cfg, "head")
        eng.dispose()
        db.session.remove()
