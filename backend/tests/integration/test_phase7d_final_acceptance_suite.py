"""Phase 7D Final Acceptance & 116-Table Full Schema Parity Suite (PRs #86-#95)."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

from scripts.backup_mysql import write_backup_manifest
from scripts.preflight_check import run_preflight
from scripts.verify_backup_integrity import verify_backup_archive
from scripts.verify_mysql_schema import EXPECTED_CORE_TABLES


def test_phase7d_116_tables_parity_and_head_upgrade(tmp_path, monkeypatch):
    assert len(EXPECTED_CORE_TABLES) == 116
    assert "automation_webhook_deliveries" in EXPECTED_CORE_TABLES

    from agrimind import create_app

    db_file = tmp_path / "full_0067_acceptance.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    with isolated_app.app_context():
        command.upgrade(cfg, "20261208_0067")
        tables = set(inspect(create_engine(db_url)).get_table_names())
        missing = sorted(set(EXPECTED_CORE_TABLES) - tables)
        assert missing == []

    # Backup manifest + SQLite integrity check against upgraded DB
    write_backup_manifest(db_file, "agrimind_acceptance")
    rep = verify_backup_archive(db_file)
    assert rep["manifest_verified"] is True
    assert rep["structure_verified"] is True


def test_phase7d_final_acceptance_end_to_end(client, make_user, auth_headers):
    make_user("accept.admin@agrimind.test", role_name="admin")
    hdr = auth_headers("accept.admin@agrimind.test")["headers"]

    # 1. Health & readiness diagnostics + preflight checks
    ready = client.get("/api/v1/health/ready")
    assert ready.status_code == 200
    assert ready.get_json()["table_count"] >= 116
    assert run_preflight()["deploy_manifests_complete"] is True

    # 2. Automation Rule -> Signed Webhook -> Replay Verification
    rule_id = client.post(
        "/api/v1/notifications/automation-rules",
        headers=hdr,
        json={"name": "Final Acceptance Webhook", "trigger_type": "weather_advisory", "action_type": "create_notification"},
    ).get_json()["data"]["id"]
    whk = client.post(
        f"/api/v1/notifications/automation-rules/{rule_id}/dispatch-webhook",
        headers=hdr,
        json={"target_url": "https://hooks.agrimind.example/final-acceptance"},
    )
    assert whk.status_code == 201
    whk_data = whk.get_json()["data"]
    assert (
        client.post(
            "/api/v1/notifications/automation-webhooks/verify",
            headers=hdr,
            json={"payload": whk_data["payload"], "signature_header": whk_data["signature_header"]},
        ).get_json()["data"]["valid"]
        is True
    )
