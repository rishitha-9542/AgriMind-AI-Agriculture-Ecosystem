"""Integration tests for Phase 7C PR #82: Enterprise Tenant Usage Metering Snapshots."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_tenant_usage_metering_capture_and_rbac(client, make_user, auth_headers):
    make_user("meter.admin@farm.test", role_name="admin")
    make_user("meter.farmer@farm.test", role_name="farmer")
    admin_hdr = auth_headers("meter.admin@farm.test")["headers"]
    farmer_hdr = auth_headers("meter.farmer@farm.test")["headers"]

    # Farmer cannot access enterprise quota metering
    assert client.post("/api/v1/reports/quotas/meter", headers=farmer_hdr, json={}).status_code == 403
    assert client.get("/api/v1/reports/quotas/usage-snapshots", headers=farmer_hdr).status_code == 403

    cap = client.post("/api/v1/reports/quotas/meter", headers=admin_hdr, json={})
    assert cap.status_code == 201
    d = cap.get_json()["data"]
    assert d["snapshot_code"].startswith("METER-")
    assert d["users_count"] >= 2
    assert d["storage_estimate_mb"] >= 1.5
    assert isinstance(d["breached_limits"], list)

    listed = client.get("/api/v1/reports/quotas/usage-snapshots", headers=admin_hdr)
    assert listed.status_code == 200
    assert len(listed.get_json()["data"]["items"]) == 1


def test_migration_0065_upgrade_downgrade(tmp_path, monkeypatch):
    from agrimind import create_app

    db_file = tmp_path / "mig_0065.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    with isolated_app.app_context():
        command.upgrade(cfg, "20261208_0065")
        assert "tenant_usage_snapshots" in set(inspect(create_engine(db_url)).get_table_names())

        command.downgrade(cfg, "20261208_0064")
        assert "tenant_usage_snapshots" not in set(inspect(create_engine(db_url)).get_table_names())

        command.upgrade(cfg, "20261208_0065")
        assert "tenant_usage_snapshots" in set(inspect(create_engine(db_url)).get_table_names())
