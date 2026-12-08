"""Integration tests for Phase 6 Unified Notification Center & Migration 0041."""

from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_notification_sync_preferences_and_mark_read(client, make_user, auth_headers):
    make_user("alerts@farm.test", role_name="farmer")
    hdr = auth_headers("alerts@farm.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "Alert Basin Farm", "district": "Pune", "state": "Maharashtra", "total_area_acres": 6.0},
    ).get_json()["data"]["id"]

    # Seed low stock item & weather advisory
    seed_res = client.post(
        "/api/v1/inventory/seeds",
        headers=hdr,
        json={
            "farm_id": farm_id,
            "sku_code": "SEED-ALERT-01",
            "crop_name": "Wheat",
            "variety_name": "HD-2967",
            "batch_number": "BATCH-A1",
            "quantity_on_hand": 4,
            "reorder_level": 10,
            "unit": "kg",
        },
    )
    assert seed_res.status_code == 201

    adv_res = client.post(
        "/api/v1/weather/advisories",
        headers=hdr,
        json={
            "farm_id": farm_id,
            "advisory_type": "heatwave_alert",
            "severity": "critical",
            "valid_from": "2026-12-08",
            "valid_until": "2026-12-10",
            "headline": "Peak Afternoon Heat Stress",
            "recommended_action": "Run supplemental drip cycle after 17:00.",
        },
    )
    assert adv_res.status_code == 201

    sync1 = client.post("/api/v1/notifications/sync-alerts", headers=hdr, json={})
    assert sync1.status_code == 200
    sync1_data = sync1.get_json()["data"]
    assert sync1_data["created_total"] == 2
    assert sync1_data["created_by_source"]["weather"] == 1
    assert sync1_data["created_by_source"]["inventory"] == 1

    # Second sync is idempotent
    sync2 = client.post("/api/v1/notifications/sync-alerts", headers=hdr, json={})
    assert sync2.status_code == 200
    assert sync2.get_json()["data"]["created_total"] == 0

    inbox = client.get("/api/v1/notifications", headers=hdr)
    assert inbox.status_code == 200
    items = inbox.get_json()["data"]["items"]
    assert len(items) == 2

    # Update preferences and verify info alert suppression when min_severity='warning'
    pref_res = client.put(
        "/api/v1/notifications/preferences",
        headers=hdr,
        json={
            "min_severity": "warning",
            "digest_frequency": "daily",
            "quiet_hours_start": "23:00",
            "quiet_hours_end": "05:00",
            "muted_categories": ["iot"],
        },
    )
    assert pref_res.status_code == 200
    assert pref_res.get_json()["data"]["min_severity"] == "warning"

    suppressed = client.post(
        "/api/v1/notifications",
        headers=hdr,
        json={"category": "system", "severity": "info", "title": "Routine Info", "message": "Should be suppressed."},
    )
    assert suppressed.status_code == 409

    # Mark one read and verify digest + unread count
    first_id = items[0]["id"]
    assert client.patch(f"/api/v1/notifications/{first_id}/read", headers=hdr, json={}).status_code == 200
    summary = client.get("/api/v1/notifications/unread-summary", headers=hdr).get_json()["data"]
    assert summary["unread_count"] == 1

    digest = client.get("/api/v1/notifications/digest", headers=hdr).get_json()["data"]
    assert digest["unread_total"] == 1

    mark_all = client.post("/api/v1/notifications/mark-all-read", headers=hdr, json={})
    assert mark_all.status_code == 200
    assert mark_all.get_json()["data"]["unread_summary"]["unread_count"] == 0


def test_migration_0041_upgrade_downgrade(tmp_path, monkeypatch):
    from agrimind import create_app

    db_file = tmp_path / "mig_0041.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    with isolated_app.app_context():
        command.upgrade(cfg, "20261208_0041")
        tables = set(inspect(create_engine(db_url)).get_table_names())
        assert "notifications" in tables
        assert "notification_preferences" in tables

        command.downgrade(cfg, "20261208_0040")
        tables_after = set(inspect(create_engine(db_url)).get_table_names())
        assert "notifications" not in tables_after

        command.upgrade(cfg, "20261208_0041")
        tables_reapplied = set(inspect(create_engine(db_url)).get_table_names())
        assert "notifications" in tables_reapplied
