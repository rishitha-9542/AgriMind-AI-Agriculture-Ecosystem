"""Integration tests for Phase 7A PR #62: Agronomic Z-Score & IQR Anomaly Detection."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_agronomic_anomaly_scan_list_resolve_and_rbac(client, make_user, auth_headers):
    make_user("anom.owner@farm.test", role_name="farmer")
    make_user("anom.other@farm.test", role_name="farmer")
    hdr = auth_headers("anom.owner@farm.test")["headers"]
    other_hdr = auth_headers("anom.other@farm.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "Anomaly Ridge", "district": "Nashik", "state": "Maharashtra", "total_area_acres": 10.0},
    ).get_json()["data"]["id"]

    plot_id = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=hdr,
        json={"name": "Salt Spike Block", "area_acres": 4.0, "soil_type": "Alluvial", "irrigation_type": "Drip"},
    ).get_json()["data"]["id"]

    # Record baseline soil tests + one clear salinity EC & nitrogen spike
    samples = [
        ("2026-09-01", 88, 1.1),
        ("2026-09-20", 90, 1.0),
        ("2026-10-10", 89, 1.15),
        ("2026-11-01", 91, 1.05),
        ("2026-12-01", 88, 6.4),
    ]
    for sdate, nitro, ec in samples:
        res = client.post(
            "/api/v1/soil/tests",
            headers=hdr,
            json={
                "plot_id": plot_id,
                "sample_date": sdate,
                "nitrogen_kg_ha": nitro,
                "phosphorus_kg_ha": 40,
                "potassium_kg_ha": 55,
                "ph": 6.6,
                "ec_ds_m": ec,
            },
        )
        assert res.status_code == 201

    scan_res = client.post("/api/v1/ai/anomalies/scan", headers=hdr, json={"farm_id": farm_id})
    assert scan_res.status_code == 200
    scan_data = scan_res.get_json()["data"]
    assert scan_data["new_flags_created"] >= 1
    ec_flag = next(f for f in scan_data["flags"] if f["metric_name"] == "soil_ec_ds_m")
    assert abs(ec_flag["z_score"]) >= 1.65
    assert ec_flag["domain"] == "soil"

    # Other farmer cannot scan or update
    assert client.post("/api/v1/ai/anomalies/scan", headers=other_hdr, json={"farm_id": farm_id}).status_code == 403
    assert (
        client.post(f"/api/v1/ai/anomalies/{ec_flag['id']}/status", headers=other_hdr, json={"status": "resolved"})
        .status_code
        == 403
    )

    resolved = client.post(
        f"/api/v1/ai/anomalies/{ec_flag['id']}/status", headers=hdr, json={"status": "resolved"}
    )
    assert resolved.status_code == 200
    assert resolved.get_json()["data"]["status"] == "resolved"

    open_list = client.get(f"/api/v1/ai/anomalies?farm_id={farm_id}&status=open", headers=hdr)
    assert open_list.status_code == 200
    assert all(f["id"] != ec_flag["id"] for f in open_list.get_json()["data"]["items"])


def test_migration_0052_upgrade_downgrade(tmp_path, monkeypatch):
    from agrimind import create_app

    db_file = tmp_path / "mig_0052.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    with isolated_app.app_context():
        command.upgrade(cfg, "20261208_0052")
        assert "agronomic_anomaly_flags" in set(inspect(create_engine(db_url)).get_table_names())

        command.downgrade(cfg, "20261208_0051")
        assert "agronomic_anomaly_flags" not in set(inspect(create_engine(db_url)).get_table_names())

        command.upgrade(cfg, "20261208_0052")
        assert "agronomic_anomaly_flags" in set(inspect(create_engine(db_url)).get_table_names())
