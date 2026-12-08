"""Integration tests for Phase 7D PR #86: Automation Webhook HMAC-SHA256 Signing & Replay Verification."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

from agrimind.services.workflow_automation_service import WorkflowAutomationService


def test_webhook_hmac_signing_verification_and_ssrf_guard(client, make_user, auth_headers):
    make_user("whk.owner@farm.test", role_name="farmer")
    make_user("whk.intruder@farm.test", role_name="farmer")
    hdr = auth_headers("whk.owner@farm.test")["headers"]
    other_hdr = auth_headers("whk.intruder@farm.test")["headers"]

    rule_res = client.post(
        "/api/v1/notifications/automation-rules",
        headers=hdr,
        json={
            "name": "Critical Heatwave Webhook",
            "trigger_type": "weather_advisory",
            "action_type": "create_notification",
            "cooldown_minutes": 30,
        },
    )
    assert rule_res.status_code == 201
    rule_id = rule_res.get_json()["data"]["id"]

    # SSRF guard blocks loopback / cloud metadata URLs
    assert (
        client.post(
            f"/api/v1/notifications/automation-rules/{rule_id}/dispatch-webhook",
            headers=hdr,
            json={"target_url": "http://169.254.169.254/latest/meta-data"},
        ).status_code
        == 400
    )

    # RBAC blocks cross-user dispatch
    assert (
        client.post(
            f"/api/v1/notifications/automation-rules/{rule_id}/dispatch-webhook",
            headers=other_hdr,
            json={"target_url": "https://hooks.partner.example/agrimind"},
        ).status_code
        == 403
    )

    disp = client.post(
        f"/api/v1/notifications/automation-rules/{rule_id}/dispatch-webhook",
        headers=hdr,
        json={"target_url": "https://hooks.partner.example/agrimind", "event_context": {"severity": "critical"}},
    )
    assert disp.status_code == 201
    d = disp.get_json()["data"]
    assert d["delivery_uid"].startswith("WHK-")
    assert "v1=" in d["signature_header"]
    assert len(d["payload_sha256"]) == 64

    # Server signature verification endpoint accepts authentic signature & rejects tampered payloads
    ver_ok = client.post(
        "/api/v1/notifications/automation-webhooks/verify",
        headers=hdr,
        json={"payload": d["payload"], "signature_header": d["signature_header"]},
    )
    assert ver_ok.status_code == 200
    assert ver_ok.get_json()["data"]["valid"] is True

    tampered = dict(d["payload"], action_type="tampered")
    assert (
        client.post(
            "/api/v1/notifications/automation-webhooks/verify",
            headers=hdr,
            json={"payload": tampered, "signature_header": d["signature_header"]},
        ).status_code
        == 401
    )

    # Anti-replay timestamp tolerance check
    old_sig, _, _ = WorkflowAutomationService.sign_webhook_payload("test-secret", '{"a":1}', timestamp=1_000_000)
    try:
        WorkflowAutomationService.verify_webhook_signature(
            "test-secret", '{"a":1}', old_sig, tolerance_seconds=300, now_ts=1_000_500
        )
        raise AssertionError("Expected replay expiration ApiError")
    except Exception as exc:
        assert getattr(exc, "code", None) == "WEBHOOK_REPLAY_EXPIRED"


def test_migration_0067_upgrade_downgrade(tmp_path, monkeypatch):
    from agrimind import create_app

    db_file = tmp_path / "mig_0067.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    with isolated_app.app_context():
        command.upgrade(cfg, "20261208_0067")
        assert "automation_webhook_deliveries" in set(inspect(create_engine(db_url)).get_table_names())

        command.downgrade(cfg, "20261208_0066")
        assert "automation_webhook_deliveries" not in set(inspect(create_engine(db_url)).get_table_names())

        command.upgrade(cfg, "20261208_0067")
        assert "automation_webhook_deliveries" in set(inspect(create_engine(db_url)).get_table_names())
