"""Integration tests for Phase 6 Workflow Automation Engine & Migration 0042."""

from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_workflow_automation_dry_run_execute_and_cooldown(client, make_user, auth_headers):
    make_user("auto@farm.test", role_name="farmer")
    hdr = auth_headers("auto@farm.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "Automated Ridge Farm", "district": "Nashik", "state": "Maharashtra", "total_area_acres": 8.0},
    ).get_json()["data"]["id"]

    plot_res = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=hdr,
        json={
            "name": "Block Alpha",
            "area_acres": 3.5,
            "soil_type": "Loamy",
            "current_crop": "Grapes",
            "irrigation_type": "Drip",
        },
    )
    assert plot_res.status_code == 201
    plot_id = plot_res.get_json()["data"]["id"]

    # Create active irrigation schedule + heavy rain drainage advisory
    sched_res = client.post(
        "/api/v1/irrigation/schedules",
        headers=hdr,
        json={
            "plot_id": plot_id,
            "schedule_code": "SCH-AUTO-01",
            "title": "Daily Grape Drip",
            "crop_name": "Grapes",
            "irrigation_method": "Drip",
            "frequency": "daily",
            "interval_days": 1,
            "start_date": "2026-12-08",
            "planned_liters": 1200,
        },
    )
    assert sched_res.status_code == 201
    sched_id = sched_res.get_json()["data"]["id"]

    adv_res = client.post(
        "/api/v1/weather/advisories",
        headers=hdr,
        json={
            "farm_id": farm_id,
            "plot_id": plot_id,
            "advisory_type": "heavy_rain_drainage",
            "severity": "critical",
            "valid_from": "2026-12-08",
            "valid_until": "2026-12-10",
            "headline": "Heavy Rain Forecast 95mm",
            "recommended_action": "Pause scheduled irrigation and inspect drainage trenches.",
        },
    )
    assert adv_res.status_code == 201

    # Rule 1: Pause irrigation on weather advisory
    r1_res = client.post(
        "/api/v1/notifications/automation-rules",
        headers=hdr,
        json={
            "name": "Auto-Pause Drip On Heavy Rain",
            "farm_id": farm_id,
            "trigger_type": "weather_advisory",
            "condition": {"advisory_type": "heavy_rain_drainage", "min_severity": "warning"},
            "action_type": "pause_irrigation_schedule",
            "action_params": {"plot_id": plot_id},
            "cooldown_minutes": 120,
        },
    )
    assert r1_res.status_code == 201
    r1_id = r1_res.get_json()["data"]["id"]

    # Dry-run should preview without modifying schedule status
    dry = client.post(f"/api/v1/notifications/automation-rules/{r1_id}/evaluate", headers=hdr, json={"dry_run": True})
    assert dry.status_code == 200
    assert dry.get_json()["data"]["status"] == "dry_run"
    assert dry.get_json()["data"]["matched_count"] == 1

    # Live run pauses schedule
    live = client.post(f"/api/v1/notifications/automation-rules/{r1_id}/evaluate", headers=hdr, json={"dry_run": False})
    assert live.status_code == 200
    live_data = live.get_json()["data"]
    assert live_data["status"] == "executed"
    assert sched_id in live_data["action_artifact"]["paused_schedule_ids"]

    # Immediate rerun hits cooldown guard
    cooldown = client.post(
        f"/api/v1/notifications/automation-rules/{r1_id}/evaluate", headers=hdr, json={"dry_run": False}
    )
    assert cooldown.status_code == 200
    assert cooldown.get_json()["data"]["status"] == "skipped_cooldown"

    # Rule 2: Weather advisory -> schedule scouting mission + evaluate-all
    r2_res = client.post(
        "/api/v1/notifications/automation-rules",
        headers=hdr,
        json={
            "name": "Dispatch Storm Damage Scout",
            "farm_id": farm_id,
            "trigger_type": "weather_advisory",
            "action_type": "schedule_scouting_mission",
            "action_params": {"plot_id": plot_id, "priority": "urgent"},
            "cooldown_minutes": 0,
        },
    )
    assert r2_res.status_code == 201
    all_res = client.post("/api/v1/notifications/automation-rules/evaluate-all", headers=hdr, json={})
    assert all_res.status_code == 200
    assert all_res.get_json()["data"]["executed_count"] == 1

    exec_logs = client.get("/api/v1/notifications/automation-rules/executions", headers=hdr)
    assert exec_logs.status_code == 200
    assert len(exec_logs.get_json()["data"]["items"]) >= 4


def test_migration_0042_upgrade_downgrade(tmp_path, monkeypatch):
    from agrimind import create_app

    db_file = tmp_path / "mig_0042.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    with isolated_app.app_context():
        command.upgrade(cfg, "20261208_0042")
        tables = set(inspect(create_engine(db_url)).get_table_names())
        assert "automation_rules" in tables
        assert "automation_execution_logs" in tables

        command.downgrade(cfg, "20261208_0041")
        tables_after = set(inspect(create_engine(db_url)).get_table_names())
        assert "automation_rules" not in tables_after

        command.upgrade(cfg, "20261208_0042")
        assert "automation_execution_logs" in set(inspect(create_engine(db_url)).get_table_names())
