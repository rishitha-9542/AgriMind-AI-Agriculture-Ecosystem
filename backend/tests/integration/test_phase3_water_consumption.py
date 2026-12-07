"""Phase 3 PR 5 integration tests: Water consumption logs, source budgets, alert thresholds, and migration 0006."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_water_logs_budgets_alerts_and_summary(client, make_user, auth_headers):
    make_user("water.farmer@example.com", role_name="farmer", full_name="Water Farmer")
    make_user("water.other@example.com", role_name="farmer", full_name="Other Farmer")

    farmer_hdr = auth_headers("water.farmer@example.com")["headers"]
    other_hdr = auth_headers("water.other@example.com")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=farmer_hdr,
        json={"name": "Aqua Drip Estate", "total_area_acres": 9.0, "district": "Satara", "state": "Maharashtra"},
    ).get_json()["data"]["id"]

    plot_id = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=farmer_hdr,
        json={"name": "Borewell Plot", "area_acres": 4.0, "soil_type": "Black Cotton", "irrigation_type": "Drip"},
    ).get_json()["data"]["id"]

    # Create monthly borewell water budget of 10,000L with 80% alert threshold
    budget_res = client.post(
        "/api/v1/irrigation/budgets",
        headers=farmer_hdr,
        json={
            "farm_id": farm_id,
            "water_source": "borewell",
            "period_type": "monthly",
            "period_start": "2026-12-01",
            "period_end": "2026-12-31",
            "allocated_liters": 10000,
            "alert_threshold_pct": 80,
        },
    )
    assert budget_res.status_code == 201
    assert budget_res.get_json()["data"]["utilization_pct"] == 0.0

    # Log 8500L across borewell -> triggers budget alert (85% >= 80%)
    log_res = client.post(
        "/api/v1/irrigation/logs",
        headers=farmer_hdr,
        json={
            "plot_id": plot_id,
            "irrigated_date": "2026-12-05",
            "water_source": "borewell",
            "irrigation_method": "Drip",
            "volume_liters": 8500,
            "duration_minutes": 100,
            "moisture_before_pct": 22.0,
            "moisture_after_pct": 38.5,
            "pump_energy_kwh": 14.2,
        },
    )
    assert log_res.status_code == 201
    log_data = log_res.get_json()["data"]
    assert log_data["flow_rate_lpm"] == 85.0
    assert log_data["moisture_gain_pct"] == 16.5

    # Verify budget alert & summary
    budgets_list = client.get(f"/api/v1/irrigation/budgets?farm_id={farm_id}", headers=farmer_hdr).get_json()["data"]["items"]
    assert len(budgets_list) == 1
    assert budgets_list[0]["consumed_liters"] == 8500.0
    assert budgets_list[0]["remaining_liters"] == 1500.0
    assert budgets_list[0]["is_alert_triggered"] is True

    summary_res = client.get("/api/v1/irrigation/summary", headers=farmer_hdr)
    assert summary_res.status_code == 200
    summary = summary_res.get_json()["data"]
    assert summary["total_logs"] == 1
    assert summary["total_volume_liters"] == 8500.0
    assert summary["avg_moisture_gain_pct"] == 16.5
    assert summary["budget_alerts_triggered"] == 1

    # Unrelated farmer sees zero logs / zero volume
    other_summary = client.get("/api/v1/irrigation/summary", headers=other_hdr).get_json()["data"]
    assert other_summary["total_logs"] == 0


def test_water_consumption_migration_0006_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0006.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        engine = create_engine(db_url)
        command.upgrade(cfg, "20261207_0006")
        tables_up = set(inspect(engine).get_table_names())
        assert {"water_consumption_logs", "water_budgets"}.issubset(tables_up)

        command.downgrade(cfg, "20261207_0005")
        tables_down = set(inspect(engine).get_table_names())
        assert "water_consumption_logs" not in tables_down
        assert "water_budgets" not in tables_down
        assert "irrigation_schedules" in tables_down

        command.upgrade(cfg, "head")
        engine.dispose()
        db.session.remove()
