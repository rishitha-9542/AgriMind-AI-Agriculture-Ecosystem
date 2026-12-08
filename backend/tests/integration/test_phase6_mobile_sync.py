"""Integration tests for Phase 6 Mobile Field Summary, Offline Sync Queue & Migration 0045."""

from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_mobile_summary_offline_batch_sync_and_deduplication(client, make_user, auth_headers):
    make_user("mobile@field.test", role_name="farmer")
    hdr = auth_headers("mobile@field.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "Pocket Plot Farm", "district": "Kolhapur", "state": "Maharashtra", "total_area_acres": 7.0},
    ).get_json()["data"]["id"]

    plot_id = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=hdr,
        json={"name": "Sugarcane Strip", "area_acres": 3.0, "soil_type": "Black Cotton", "irrigation_type": "Drip"},
    ).get_json()["data"]["id"]

    summary = client.get("/api/v1/dashboard/mobile-summary", headers=hdr)
    assert summary.status_code == 200
    s_data = summary.get_json()["data"]
    assert len(s_data["farms"]) == 1
    assert len(s_data["plots"]) == 1

    # Sync batch with 3 capture types + 1 duplicate offline_client_id check
    batch_res = client.post(
        "/api/v1/dashboard/mobile-sync",
        headers=hdr,
        json={
            "device_label": "Android Pocket Client",
            "batch_uuid": "BATCH-TEST-001",
            "items": [
                {
                    "offline_client_id": "cap-water-1",
                    "farm_id": farm_id,
                    "plot_id": plot_id,
                    "capture_type": "irrigation_log",
                    "payload": {"volume_liters": 650, "duration_minutes": 40, "notes": "Evening drip run"},
                },
                {
                    "offline_client_id": "cap-crop-1",
                    "farm_id": farm_id,
                    "plot_id": plot_id,
                    "capture_type": "crop_health_note",
                    "payload": {"notes": "Lower canopy green and pest-free"},
                },
                {
                    "offline_client_id": "cap-scout-1",
                    "farm_id": farm_id,
                    "plot_id": plot_id,
                    "capture_type": "scouting_note",
                    "payload": {"title": "North Corner Check", "notes": "No red rot visible"},
                },
            ],
        },
    )
    assert batch_res.status_code == 200
    b_data = batch_res.get_json()["data"]
    assert b_data["batch"]["applied_items_count"] == 3
    assert b_data["batch"]["duplicate_skipped_count"] == 0

    # New batch repeating offline_client_id 'cap-water-1' is deduplicated idempotently
    dup_res = client.post(
        "/api/v1/dashboard/mobile-sync",
        headers=hdr,
        json={
            "device_label": "Android Pocket Client",
            "batch_uuid": "BATCH-TEST-002",
            "items": [
                {
                    "offline_client_id": "cap-water-1",
                    "farm_id": farm_id,
                    "plot_id": plot_id,
                    "capture_type": "irrigation_log",
                    "payload": {"volume_liters": 650},
                }
            ],
        },
    )
    assert dup_res.status_code == 200
    assert dup_res.get_json()["data"]["batch"]["duplicate_skipped_count"] == 1
    assert dup_res.get_json()["data"]["batch"]["applied_items_count"] == 0

    captures = client.get("/api/v1/dashboard/mobile-captures", headers=hdr)
    assert captures.status_code == 200
    assert len(captures.get_json()["data"]["items"]) == 3


def test_migration_0045_upgrade_downgrade(tmp_path, monkeypatch):
    from agrimind import create_app

    db_file = tmp_path / "mig_0045.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    with isolated_app.app_context():
        command.upgrade(cfg, "20261208_0045")
        tables = set(inspect(create_engine(db_url)).get_table_names())
        assert "mobile_field_sync_batches" in tables
        assert "field_quick_captures" in tables

        command.downgrade(cfg, "20261208_0044")
        tables_after = set(inspect(create_engine(db_url)).get_table_names())
        assert "field_quick_captures" not in tables_after

        command.upgrade(cfg, "20261208_0045")
        assert "mobile_field_sync_batches" in set(inspect(create_engine(db_url)).get_table_names())
