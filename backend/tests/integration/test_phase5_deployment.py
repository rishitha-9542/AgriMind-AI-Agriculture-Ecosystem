"""Phase 5 PR 28 Deployment Readiness tests: health probes, JSON logging, backup builder, schema verifier, WSGI & static assets."""

import json
import logging
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory

from scripts.backup_mysql import build_backup_command
from scripts.verify_mysql_schema import inspect_database


PROJECT_ROOT = Path(__file__).resolve().parents[3]


def test_liveness_readiness_and_json_logging(app, client, capsys):
    live = client.get("/api/v1/health/live")
    assert live.status_code == 200
    assert live.get_json()["probe"] == "live"

    ready = client.get("/api/v1/health/ready")
    assert ready.status_code == 200
    body = ready.get_json()
    assert body["probe"] == "ready"
    assert body["schema_ready"] is True

    # JSON log emission with request context formatting
    app.config["LOG_FORMAT"] = "json"
    from agrimind.common.logging_config import JsonLogFormatter

    fmt = JsonLogFormatter()
    with app.test_request_context("/api/v1/health"):
        rec = logging.LogRecord("agrimind", logging.INFO, __file__, 1, "Deployment smoke log", (), None)
        parsed = json.loads(fmt.format(rec))
        assert parsed["level"] == "INFO"
        assert parsed["message"] == "Deployment smoke log"
        assert parsed["path"] == "/api/v1/health"


def test_backup_command_sanitizer_and_schema_inspector(tmp_path, monkeypatch):
    cmd, env = build_backup_command(
        "mysql+pymysql://agrimind:SecretPass123@127.0.0.1:3306/agrimind_db?charset=utf8mb4",
        tmp_path / "backup.sql",
    )
    assert "--single-transaction" in cmd
    assert "SecretPass123" not in " ".join(cmd)
    assert env["MYSQL_PWD"] == "SecretPass123"

    # Full Alembic migration + schema completeness verification
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "schema_verify.db"
    db_url = f"sqlite:///{db_file.as_posix()}"
    backend_dir = PROJECT_ROOT / "backend"
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        command.upgrade(cfg, "head")
        report = inspect_database(db_url)
        assert report["schema_complete"] is True
        assert report["missing_expected_tables"] == []
        assert report["alembic_version"] == ScriptDirectory.from_config(cfg).get_current_head()
        assert report["foreign_key_count"] >= 40
        db.session.remove()


def test_deployment_files_and_static_dist_assets_present():
    assert (PROJECT_ROOT / "docker-compose.yml").is_file()
    assert (PROJECT_ROOT / "backend" / "Dockerfile").is_file()
    assert (PROJECT_ROOT / "backend" / "wsgi.py").is_file()
    assert (PROJECT_ROOT / "frontend" / "Dockerfile").is_file()
    assert (PROJECT_ROOT / "frontend" / "nginx.conf").is_file()
    assert (PROJECT_ROOT / "docs" / "deployment.md").is_file()
    dist_index = PROJECT_ROOT / "frontend" / "dist" / "index.html"
    assert dist_index.is_file()
