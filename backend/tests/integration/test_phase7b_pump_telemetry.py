"""Integration tests for Phase 7B PR #70: Pump Energy Telemetry & Cavitation Alerts."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_pump_energy_telemetry_cavitation_and_efficiency(client, make_user, auth_headers):
    make_user("pump7b.farmer@farm.test", role_name="farmer")
    make_user("pump7b.other@farm.test", role_name="farmer")
    hdr = auth_headers("pump7b.farmer@farm.test")["headers"]
    other_hdr = auth_headers("pump7b.other@farm.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "Solar Lift Farm", "district": "Solapur", "state": "Maharashtra", "total_area_acres": 12.0},
    ).get_json()["data"]["id"]

    # Unauthorized blocked
    assert (
        client.post(
            "/api/v1/irrigation/pump-telemetry",
            headers=other_hdr,
            json={"farm_id": farm_id, "pump_name": "P1", "runtime_minutes": 30, "power_kw": 3.0, "water_pumped_liters": 5000},
        ).status_code
        == 403
    )

    # Normal solar run
    ok = client.post(
        "/api/v1/irrigation/pump-telemetry",
        headers=hdr,
        json={"farm_id": farm_id, "pump_name": "Solar Borewell", "energy_source": "solar", "runtime_minutes": 60, "power_kw": 3.0, "water_pumped_liters": 8000},
    )
    assert ok.status_code == 201
    ok_d = ok.get_json()["data"]
    assert ok_d["energy_kwh"] == 3.0
    assert ok_d["energy_cost_inr"] == 0.0
    assert ok_d["cavitation_alert"] is False

    # Dry-run cavitation run (high power, negligible water)
    cav = client.post(
        "/api/v1/irrigation/pump-telemetry",
        headers=hdr,
        json={"farm_id": farm_id, "pump_name": "Grid Booster", "energy_source": "grid", "runtime_minutes": 30, "power_kw": 4.0, "water_pumped_liters": 40},
    )
    assert cav.status_code == 201
    assert cav.get_json()["data"]["cavitation_alert"] is True
    assert cav.get_json()["data"]["energy_cost_inr"] == 15.0

    eff = client.get(f"/api/v1/irrigation/pump-efficiency?farm_id={farm_id}", headers=hdr)
    assert eff.status_code == 200
    eff_d = eff.get_json()["data"]
    assert eff_d["total_runs"] == 2
    assert eff_d["cavitation_alerts"] == 1
    assert eff_d["solar_energy_share_pct"] == 60.0


def test_migration_0056_upgrade_downgrade(tmp_path, monkeypatch):
    from agrimind import create_app

    db_file = tmp_path / "mig_0056.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    with isolated_app.app_context():
        command.upgrade(cfg, "20261208_0056")
        assert "pump_energy_telemetry" in set(inspect(create_engine(db_url)).get_table_names())

        command.downgrade(cfg, "20261208_0055")
        assert "pump_energy_telemetry" not in set(inspect(create_engine(db_url)).get_table_names())

        command.upgrade(cfg, "20261208_0056")
        assert "pump_energy_telemetry" in set(inspect(create_engine(db_url)).get_table_names())
