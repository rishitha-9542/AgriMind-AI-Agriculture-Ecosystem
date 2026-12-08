"""Integration tests for Phase 6 Agronomic Calendar, Work Orders & Harvest Readiness."""

from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_field_calendar_tasks_and_harvest_readiness(client, make_user, auth_headers):
    make_user("ops@farm.test", role_name="farmer")
    hdr = auth_headers("ops@farm.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "Cycle Planner Farm", "district": "Karnal", "state": "Haryana", "total_area_acres": 12.0},
    ).get_json()["data"]["id"]

    plot_id = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=hdr,
        json={
            "name": "Wheat Block West",
            "area_acres": 5.0,
            "soil_type": "Alluvial",
            "irrigation_type": "Canal",
            "current_crop": "Wheat",
        },
    ).get_json()["data"]["id"]

    # Auto-generate Wheat season milestones
    gen = client.post(
        "/api/v1/operations/calendar/generate",
        headers=hdr,
        json={"plot_id": plot_id, "crop_name": "wheat", "sowing_date": "2026-08-01"},
    )
    assert gen.status_code == 201
    gen_data = gen.get_json()["data"]
    assert gen_data["tasks_created"] == 6
    first_task_id = gen_data["tasks"][0]["id"]

    # Transition task -> in_progress -> completed with auto labor finance expense
    assert (
        client.patch(
            f"/api/v1/operations/tasks/{first_task_id}/status",
            headers=hdr,
            json={"status": "in_progress"},
        ).status_code
        == 200
    )
    done = client.patch(
        f"/api/v1/operations/tasks/{first_task_id}/status",
        headers=hdr,
        json={"status": "completed", "actual_labor_hours": 14.5, "record_labor_expense": True},
    )
    assert done.status_code == 200
    assert done.get_json()["data"]["finance_transaction_id"] is not None

    # Evaluate harvest readiness at maturity (~129 days after sowing)
    eval_res = client.post(
        "/api/v1/operations/harvest-readiness/evaluate",
        headers=hdr,
        json={
            "plot_id": plot_id,
            "crop_name": "wheat",
            "sowing_date": "2026-08-01",
            "evaluation_date": "2026-12-08",
            "forecast_rain_mm": 0.0,
        },
    )
    assert eval_res.status_code == 201
    r_data = eval_res.get_json()["data"]
    assert r_data["readiness_status"] == "optimal_window"
    assert r_data["estimated_yield_kg"] > 8000

    summary = client.get("/api/v1/operations/summary", headers=hdr)
    assert summary.status_code == 200
    assert summary.get_json()["data"]["completed_tasks_count"] == 1
    assert summary.get_json()["data"]["logged_crew_hours"] == 14.5


def test_migration_0047_upgrade_downgrade(tmp_path, monkeypatch):
    from agrimind import create_app

    db_file = tmp_path / "mig_0047.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    with isolated_app.app_context():
        command.upgrade(cfg, "20261208_0047")
        tables = set(inspect(create_engine(db_url)).get_table_names())
        assert "field_tasks" in tables
        assert "harvest_readiness_checks" in tables

        command.downgrade(cfg, "20261208_0046")
        tables_after = set(inspect(create_engine(db_url)).get_table_names())
        assert "field_tasks" not in tables_after

        command.upgrade(cfg, "20261208_0047")
        assert "harvest_readiness_checks" in set(inspect(create_engine(db_url)).get_table_names())
