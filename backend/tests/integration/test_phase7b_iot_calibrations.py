"""Integration tests for Phase 7B PR #67: IoT Device Calibration Logs & Offset Updates."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_iot_device_calibration_updates_offset_and_telemetry(client, make_user, auth_headers):
    make_user("cal7b.farmer@farm.test", role_name="farmer")
    make_user("cal7b.other@farm.test", role_name="farmer")
    hdr = auth_headers("cal7b.farmer@farm.test")["headers"]
    other_hdr = auth_headers("cal7b.other@farm.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "Probe Precision Farm", "district": "Satara", "state": "Maharashtra", "total_area_acres": 9.0},
    ).get_json()["data"]["id"]

    dev = client.post(
        "/api/v1/iot/devices",
        headers=hdr,
        json={"farm_id": farm_id, "device_uid": "AGRI-CAL-01", "name": "Probe C1", "device_type": "soil_moisture"},
    ).get_json()["data"]
    dev_id = dev["id"]

    # Unauthorized other farmer blocked
    assert (
        client.post(
            f"/api/v1/iot/devices/{dev_id}/calibrations",
            headers=other_hdr,
            json={"reference_reading": 46.0, "measured_reading": 43.0},
        ).status_code
        == 403
    )

    cal = client.post(
        f"/api/v1/iot/devices/{dev_id}/calibrations",
        headers=hdr,
        json={"reference_reading": 46.0, "measured_reading": 42.5, "notes": "Gravimetric oven test"},
    )
    assert cal.status_code == 201
    cal_data = cal.get_json()["data"]
    assert cal_data["computed_offset"] == 3.5
    assert cal_data["device_calibration_offset"] == 3.5

    # Next reading should apply +3.5 offset automatically
    reading = client.post(
        "/api/v1/iot/telemetry",
        headers=hdr,
        json={"device_id": dev_id, "soil_moisture_pct": 40.0},
    )
    assert reading.status_code == 201
    assert reading.get_json()["data"]["soil_moisture_pct"] == 43.5

    logs = client.get(f"/api/v1/iot/devices/{dev_id}/calibrations", headers=hdr)
    assert logs.status_code == 200
    assert len(logs.get_json()["data"]["items"]) == 1


def test_migration_0054_upgrade_downgrade(tmp_path, monkeypatch):
    from agrimind import create_app

    db_file = tmp_path / "mig_0054.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    with isolated_app.app_context():
        command.upgrade(cfg, "20261208_0054")
        assert "iot_device_calibration_logs" in set(inspect(create_engine(db_url)).get_table_names())

        command.downgrade(cfg, "20261208_0053")
        assert "iot_device_calibration_logs" not in set(inspect(create_engine(db_url)).get_table_names())

        command.upgrade(cfg, "20261208_0054")
        assert "iot_device_calibration_logs" in set(inspect(create_engine(db_url)).get_table_names())
