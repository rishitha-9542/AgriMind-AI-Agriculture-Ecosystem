"""Integration tests for Phase 7B PR #73: Smart EC/pH Fertigation Injector Runs."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_fertigation_dosing_ec_deviation_and_rbac(client, make_user, auth_headers):
    make_user("fert7b.farmer@farm.test", role_name="farmer")
    make_user("fert7b.other@farm.test", role_name="farmer")
    hdr = auth_headers("fert7b.farmer@farm.test")["headers"]
    other_hdr = auth_headers("fert7b.other@farm.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "Polyhouse Green", "district": "Pune", "state": "Maharashtra", "total_area_acres": 4.0},
    ).get_json()["data"]["id"]
    plot_id = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=hdr,
        json={"name": "Polyhouse Bay A", "area_acres": 1.0, "soil_type": "Loamy", "irrigation_type": "Drip"},
    ).get_json()["data"]["id"]

    # Seed IoT high EC reading (2.9 dS/m) on plot so target 1.8 flags flush_required
    dev_id = client.post(
        "/api/v1/iot/devices",
        headers=hdr,
        json={"farm_id": farm_id, "plot_id": plot_id, "device_uid": "EC-PROBE-01", "name": "EC Sensor", "device_type": "ec_ph_probe"},
    ).get_json()["data"]["id"]
    assert client.post("/api/v1/iot/telemetry", headers=hdr, json={"device_id": dev_id, "soil_ec_ds_m": 2.9, "soil_ph": 6.4}).status_code == 201

    assert (
        client.post(
            "/api/v1/irrigation/fertigation-runs",
            headers=other_hdr,
            json={"plot_id": plot_id, "recipe_name": "Calcium Nitrate", "target_ec_ds_m": 1.8, "target_ph": 6.2, "tank_volume_liters": 1000},
        ).status_code
        == 403
    )

    res = client.post(
        "/api/v1/irrigation/fertigation-runs",
        headers=hdr,
        json={"plot_id": plot_id, "recipe_name": "NPK 19-19-19", "target_ec_ds_m": 1.8, "target_ph": 6.2, "tank_volume_liters": 1000},
    )
    assert res.status_code == 201
    d = res.get_json()["data"]
    assert d["concentrate_kg"] == 1.17
    assert d["observed_ec_ds_m"] == 2.9
    assert d["ec_deviation_status"] == "flush_required"

    listed = client.get(f"/api/v1/irrigation/fertigation-runs?plot_id={plot_id}", headers=hdr)
    assert listed.status_code == 200
    assert len(listed.get_json()["data"]["items"]) == 1


def test_migration_0059_upgrade_downgrade(tmp_path, monkeypatch):
    from agrimind import create_app

    db_file = tmp_path / "mig_0059.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    with isolated_app.app_context():
        command.upgrade(cfg, "20261208_0059")
        assert "fertigation_recipe_runs" in set(inspect(create_engine(db_url)).get_table_names())

        command.downgrade(cfg, "20261208_0058")
        assert "fertigation_recipe_runs" not in set(inspect(create_engine(db_url)).get_table_names())

        command.upgrade(cfg, "20261208_0059")
        assert "fertigation_recipe_runs" in set(inspect(create_engine(db_url)).get_table_names())
