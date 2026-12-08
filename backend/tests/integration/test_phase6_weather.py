"""Integration tests for Phase 6 Weather Observations, ET0/GDD Engine & Advisories."""

from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_weather_observation_et0_auto_advisories_and_iot_sync(client, make_user, auth_headers):
    make_user("wx.farmer@agrimind.test", role_name="farmer")
    hdr = auth_headers("wx.farmer@agrimind.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={
            "name": "Solapur Semi-Arid Farm",
            "district": "Solapur",
            "state": "Maharashtra",
            "total_area_acres": 6.0,
            "latitude": 17.66,
            "longitude": 75.91,
        },
    ).get_json()["data"]["id"]

    # Log extreme heatwave + windy observation -> triggers heatwave & spray_drift advisories automatically
    obs_resp = client.post(
        "/api/v1/weather/observations",
        headers=hdr,
        json={
            "farm_id": farm_id,
            "observed_date": "2026-12-08",
            "record_kind": "observed",
            "temp_min_c": 24.0,
            "temp_max_c": 41.5,
            "humidity_pct": 30.0,
            "rainfall_mm": 0.0,
            "wind_speed_kmh": 24.0,
        },
    )
    assert obs_resp.status_code == 201
    obs = obs_resp.get_json()["data"]
    assert obs["et0_mm_day"] > 5.0
    assert obs["gdd_base10"] > 20.0
    assert obs["spray_window_status"] == "unsafe"
    assert len(obs["generated_advisories"]) >= 2

    adv_id = obs["generated_advisories"][0]["id"]
    ack = client.post(f"/api/v1/weather/advisories/{adv_id}/acknowledge", headers=hdr)
    assert ack.status_code == 200
    assert ack.get_json()["data"]["status"] == "acknowledged"

    res = client.post(f"/api/v1/weather/advisories/{adv_id}/resolve", headers=hdr)
    assert res.status_code == 200
    assert res.get_json()["data"]["status"] == "resolved"

    # Register IoT weather node, ingest air_temp reading, and sync into WeatherObservation
    dev_id = client.post(
        "/api/v1/iot/devices",
        headers=hdr,
        json={
            "farm_id": farm_id,
            "device_uid": "WX-NODE-01",
            "name": "Canopy Weather Station",
            "device_type": "weather_node",
        },
    ).get_json()["data"]["id"]
    client.post(
        "/api/v1/iot/telemetry",
        headers=hdr,
        json={"device_id": dev_id, "air_temp_c": 27.5, "humidity_pct": 68.0, "rainfall_mm": 4.2},
    )

    sync_resp = client.post("/api/v1/weather/sync-iot", headers=hdr, json={"farm_id": farm_id})
    assert sync_resp.status_code == 201
    synced = sync_resp.get_json()["data"]
    assert synced["source"] == "iot_node"
    assert synced["rainfall_mm"] == 4.2

    summary = client.get(f"/api/v1/weather/farms/{farm_id}/summary", headers=hdr).get_json()["data"]
    assert summary["observation_count"] == 2
    assert summary["total_rainfall_mm"] == 4.2
    assert summary["cumulative_gdd_base10"] > 35.0


def test_weather_migration_0031_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0031.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        eng = create_engine(db_url)
        command.upgrade(cfg, "20261208_0031")
        assert {"weather_observations", "weather_advisories"}.issubset(set(inspect(eng).get_table_names()))

        command.downgrade(cfg, "20261208_0030")
        down_tables = set(inspect(eng).get_table_names())
        assert "weather_observations" not in down_tables
        assert "iot_automation_triggers" in down_tables

        command.upgrade(cfg, "head")
        eng.dispose()
        db.session.remove()
