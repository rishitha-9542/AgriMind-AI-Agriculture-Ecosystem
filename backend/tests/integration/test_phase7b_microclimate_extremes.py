"""Integration tests for Phase 7B PR #71: Microclimate Frost, Heatwave & Wind Extremes."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_microclimate_frost_and_heatwave_scan_and_resolve(client, make_user, auth_headers):
    make_user("ext7b.farmer@farm.test", role_name="farmer")
    make_user("ext7b.other@farm.test", role_name="farmer")
    hdr = auth_headers("ext7b.farmer@farm.test")["headers"]
    other_hdr = auth_headers("ext7b.other@farm.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "Frost Ridge Orchard", "district": "Shimla", "state": "Himachal Pradesh", "total_area_acres": 8.0},
    ).get_json()["data"]["id"]

    # Log sub-zero night frost + IoT high humidity telemetry
    assert (
        client.post(
            "/api/v1/weather/observations",
            headers=hdr,
            json={
                "farm_id": farm_id,
                "observed_date": "2026-12-08",
                "temp_min_c": 0.5,
                "temp_max_c": 14.0,
                "humidity_pct": 91.0,
                "rainfall_mm": 0.0,
                "wind_speed_kmh": 38.0,
            },
        ).status_code
        == 201
    )

    assert client.post(f"/api/v1/weather/farms/{farm_id}/extremes-scan", headers=other_hdr).status_code == 403

    scan = client.post(f"/api/v1/weather/farms/{farm_id}/extremes-scan", headers=hdr)
    assert scan.status_code == 200
    s_data = scan.get_json()["data"]
    assert s_data["new_events_count"] >= 3
    kinds = {e["hazard_kind"] for e in s_data["events"]}
    assert {"frost", "high_humidity_blight", "gale_wind"} <= kinds

    frost_ev = next(e for e in s_data["events"] if e["hazard_kind"] == "frost")
    assert frost_ev["severity"] == "critical"

    resv = client.post(f"/api/v1/weather/extremes/{frost_ev['id']}/resolve", headers=hdr)
    assert resv.status_code == 200
    assert resv.get_json()["data"]["status"] == "resolved"

    listed = client.get(f"/api/v1/weather/farms/{farm_id}/extremes", headers=hdr)
    assert listed.status_code == 200
    assert len(listed.get_json()["data"]["items"]) >= 3


def test_migration_0057_upgrade_downgrade(tmp_path, monkeypatch):
    from agrimind import create_app

    db_file = tmp_path / "mig_0057.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    with isolated_app.app_context():
        command.upgrade(cfg, "20261208_0057")
        assert "microclimate_threshold_events" in set(inspect(create_engine(db_url)).get_table_names())

        command.downgrade(cfg, "20261208_0056")
        assert "microclimate_threshold_events" not in set(inspect(create_engine(db_url)).get_table_names())

        command.upgrade(cfg, "20261208_0057")
        assert "microclimate_threshold_events" in set(inspect(create_engine(db_url)).get_table_names())
