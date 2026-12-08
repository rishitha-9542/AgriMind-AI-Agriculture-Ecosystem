"""Integration tests for Phase 6 Warehouse Cold-Storage & SHA-256 Traceability Passports."""

from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_warehouse_storage_lot_and_sha256_traceability_chain(client, make_user, auth_headers):
    make_user("trace.farmer@agrimind.test", role_name="farmer")
    hdr = auth_headers("trace.farmer@agrimind.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "Sahyadri Packhouse", "district": "Nashik", "state": "Maharashtra", "total_area_acres": 7.0},
    ).get_json()["data"]["id"]

    lot_resp = client.post(
        "/api/v1/marketplace/storage-lots",
        headers=hdr,
        json={
            "farm_id": farm_id,
            "warehouse_name": "Nashik Cold Room A",
            "crop_name": "Grapes",
            "storage_mode": "cold_room",
            "quantity_kg": 1200.0,
            "target_temp_c": 2.0,
            "current_temp_c": 2.3,
            "humidity_pct": 85.0,
            "stored_at": "2026-12-08",
        },
    )
    assert lot_resp.status_code == 201
    lot = lot_resp.get_json()["data"]
    assert lot["batch_code"].startswith("LOT-")
    assert len(lot["events"]) == 1

    # Chain two custody stages cleanly
    ev1 = client.post(
        f"/api/v1/marketplace/storage-lots/{lot['id']}/events",
        headers=hdr,
        json={"event_stage": "packed", "location_name": "Grading Line 1", "temperature_c": 3.0},
    )
    ev2 = client.post(
        f"/api/v1/marketplace/storage-lots/{lot['id']}/events",
        headers=hdr,
        json={"event_stage": "dispatched", "location_name": "Mumbai Reefer Truck", "temperature_c": 4.2},
    )
    assert ev1.status_code == 201
    assert ev2.status_code == 201
    assert ev2.get_json()["data"]["previous_hash"] == ev1.get_json()["data"]["event_hash"]

    # Verify cryptographic passport integrity endpoint
    passport = client.get(f"/api/v1/marketplace/traceability/passport/{lot['batch_code']}", headers=hdr)
    assert passport.status_code == 200
    pdata = passport.get_json()["data"]
    assert pdata["chain_valid"] is True
    assert pdata["lot"]["status"] == "dispatched"
    assert len(pdata["lot"]["events"]) == 3


def test_traceability_migration_0039_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0039.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        eng = create_engine(db_url)
        command.upgrade(cfg, "20261208_0039")
        assert {"warehouse_storage_lots", "traceability_events"}.issubset(set(inspect(eng).get_table_names()))

        command.downgrade(cfg, "20261208_0038")
        down_tables = set(inspect(eng).get_table_names())
        assert "traceability_events" not in down_tables
        assert "insurance_claims" in down_tables

        command.upgrade(cfg, "head")
        eng.dispose()
        db.session.remove()
