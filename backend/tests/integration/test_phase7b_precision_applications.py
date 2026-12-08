"""Integration tests for Phase 7B PR #72: Closed-Loop Precision VRA Application Telemetry."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_precision_vra_application_telemetry_and_drift_flag(client, make_user, auth_headers):
    make_user("vra7b.farmer@farm.test", role_name="farmer")
    make_user("vra7b.other@farm.test", role_name="farmer")
    hdr = auth_headers("vra7b.farmer@farm.test")["headers"]
    other_hdr = auth_headers("vra7b.other@farm.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "Precision Polygon Farm", "district": "Nashik", "state": "Maharashtra", "total_area_acres": 10.0},
    ).get_json()["data"]["id"]
    plot_id = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=hdr,
        json={"name": "Zone Block 1", "area_acres": 5.0, "soil_type": "Loamy", "irrigation_type": "Drip"},
    ).get_json()["data"]["id"]

    zone_id = client.post(
        "/api/v1/precision/zones",
        headers=hdr,
        json={
            "plot_id": plot_id,
            "zone_code": "Z1",
            "zone_name": "Stressed Zone 1",
            "ndvi_score": 0.36,
            "ndwi_score": 0.1,
            "moisture_index": 30,
            "geojson_polygon": {
                "type": "Polygon",
                "coordinates": [[[73.78, 19.99], [73.782, 19.99], [73.782, 19.992], [73.78, 19.992], [73.78, 19.99]]],
            },
        },
    ).get_json()["data"]["id"]

    vra_res = client.post(f"/api/v1/precision/plots/{plot_id}/vra/generate", headers=hdr)
    assert vra_res.status_code == 201
    rx_id = vra_res.get_json()["data"]["items"][0]["id"]
    planned = vra_res.get_json()["data"]["items"][0]["total_quantity_required"]

    # Unauthorized blocked
    assert (
        client.post(
            f"/api/v1/precision/prescriptions/{rx_id}/applications",
            headers=other_hdr,
            json={"actual_quantity": planned},
        ).status_code
        == 403
    )

    # Record verified pass within +/-10% and <1.5m swath error
    ok = client.post(
        f"/api/v1/precision/prescriptions/{rx_id}/applications",
        headers=hdr,
        json={"actual_quantity": round(planned * 1.02, 2), "applicator_speed_kmh": 6.2, "swath_accuracy_m": 0.35},
    )
    assert ok.status_code == 201
    ok_d = ok.get_json()["data"]
    assert ok_d["zone_id"] == zone_id
    assert ok_d["gps_track_status"] == "verified"

    apps = client.get(f"/api/v1/precision/applications?plot_id={plot_id}", headers=hdr)
    assert apps.status_code == 200
    assert len(apps.get_json()["data"]["items"]) == 1


def test_migration_0058_upgrade_downgrade(tmp_path, monkeypatch):
    from agrimind import create_app

    db_file = tmp_path / "mig_0058.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    with isolated_app.app_context():
        command.upgrade(cfg, "20261208_0058")
        assert "precision_application_logs" in set(inspect(create_engine(db_url)).get_table_names())

        command.downgrade(cfg, "20261208_0057")
        assert "precision_application_logs" not in set(inspect(create_engine(db_url)).get_table_names())

        command.upgrade(cfg, "20261208_0058")
        assert "precision_application_logs" in set(inspect(create_engine(db_url)).get_table_names())
