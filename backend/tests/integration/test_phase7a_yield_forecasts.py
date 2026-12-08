"""Integration tests for Phase 7A PR #60: Multi-Factor Crop Yield Forecasting (P10/P50/P90)."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_yield_forecast_end_to_end_and_rbac(client, make_user, auth_headers):
    make_user("yield.farmer@farm.test", role_name="farmer")
    make_user("yield.intruder@farm.test", role_name="farmer")
    hdr = auth_headers("yield.farmer@farm.test")["headers"]
    other_hdr = auth_headers("yield.intruder@farm.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "Quantile Valley", "district": "Indore", "state": "Madhya Pradesh", "total_area_acres": 12.0},
    ).get_json()["data"]["id"]

    plot_id = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=hdr,
        json={"name": "East Wheat Block", "area_acres": 5.0, "soil_type": "Loamy", "irrigation_type": "Sprinkler"},
    ).get_json()["data"]["id"]

    # Record soil lab test and weather observation for richer forecast context
    assert (
        client.post(
            "/api/v1/soil/tests",
            headers=hdr,
            json={
                "plot_id": plot_id,
                "sample_date": "2026-12-01",
                "nitrogen_kg_ha": 105,
                "phosphorus_kg_ha": 40,
                "potassium_kg_ha": 58,
                "ph": 6.6,
            },
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/v1/weather/observations",
            headers=hdr,
            json={
                "farm_id": farm_id,
                "observed_date": "2026-12-05",
                "temp_min_c": 14.0,
                "temp_max_c": 26.0,
                "humidity_pct": 58.0,
                "rainfall_mm": 18.5,
            },
        ).status_code
        == 201
    )

    res = client.post(
        "/api/v1/ai/yield-forecasts",
        headers=hdr,
        json={"plot_id": plot_id, "crop_name": "Wheat", "irrigated": True},
    )
    assert res.status_code == 201
    data = res.get_json()["data"]
    assert data["crop_name"] == "Wheat"
    assert data["p10_kg_per_acre"] < data["p50_kg_per_acre"] < data["p90_kg_per_acre"]
    assert data["factors"]["soil_source"] == "plot_lab_test"
    assert data["factors"]["weather_observations_used"] == 1

    listed = client.get(f"/api/v1/ai/yield-forecasts?plot_id={plot_id}", headers=hdr)
    assert listed.status_code == 200
    assert len(listed.get_json()["data"]["items"]) == 1

    # Other farmer cannot forecast on someone else's plot or read their farm forecasts
    assert (
        client.post(
            "/api/v1/ai/yield-forecasts",
            headers=other_hdr,
            json={"plot_id": plot_id, "crop_name": "Wheat"},
        ).status_code
        == 403
    )
    assert client.get(f"/api/v1/ai/yield-forecasts?farm_id={farm_id}", headers=other_hdr).status_code == 403


def test_migration_0050_upgrade_downgrade(tmp_path, monkeypatch):
    from agrimind import create_app

    db_file = tmp_path / "mig_0050.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    with isolated_app.app_context():
        command.upgrade(cfg, "20261208_0050")
        assert "crop_yield_forecasts" in set(inspect(create_engine(db_url)).get_table_names())

        command.downgrade(cfg, "20261208_0049")
        assert "crop_yield_forecasts" not in set(inspect(create_engine(db_url)).get_table_names())

        command.upgrade(cfg, "20261208_0050")
        assert "crop_yield_forecasts" in set(inspect(create_engine(db_url)).get_table_names())
