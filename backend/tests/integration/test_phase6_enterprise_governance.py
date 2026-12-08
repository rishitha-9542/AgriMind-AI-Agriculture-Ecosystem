"""Integration tests for Phase 6 Enterprise Governance Diagnostics, SLA Incidents & Migration 0044."""

from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_governance_diagnostics_sla_incidents_and_compliance_bundle(client, make_user, auth_headers):
    make_user("farmer@gov.test", role_name="farmer")
    make_user("admin@gov.test", role_name="admin")

    farmer_hdr = auth_headers("farmer@gov.test")["headers"]
    admin_hdr = auth_headers("admin@gov.test")["headers"]

    # Farmers are blocked from admin governance endpoints
    assert client.post("/api/v1/reports/governance/diagnostics", headers=farmer_hdr, json={}).status_code == 403

    # Create a plot lacking soil tests & offline IoT device to trigger diagnostics
    farm_id = client.post(
        "/api/v1/farms",
        headers=farmer_hdr,
        json={"name": "Governance Check Farm", "district": "Satara", "state": "Maharashtra", "total_area_acres": 9.0},
    ).get_json()["data"]["id"]

    client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=farmer_hdr,
        json={"name": "Untested Plot", "area_acres": 4.0, "soil_type": "Red", "irrigation_type": "Drip"},
    )
    dev_id = client.post(
        "/api/v1/iot/devices",
        headers=farmer_hdr,
        json={"farm_id": farm_id, "device_uid": "GOV-OFFLINE-1", "name": "Stale Node", "device_type": "weather_node"},
    ).get_json()["data"]["id"]
    client.patch(f"/api/v1/iot/devices/{dev_id}", headers=farmer_hdr, json={"status": "offline"})

    # Run diagnostics as admin
    diag1 = client.post(
        "/api/v1/reports/governance/diagnostics",
        headers=admin_hdr,
        json={"scope": "platform", "auto_open_incidents": True},
    )
    assert diag1.status_code == 201
    d1 = diag1.get_json()["data"]
    assert d1["total_issues_found"] >= 2
    assert d1["opened_incidents_count"] >= 2
    assert d1["overall_score_pct"] < 100.0

    # Second run is idempotent on open SLA incidents
    diag2 = client.post(
        "/api/v1/reports/governance/diagnostics",
        headers=admin_hdr,
        json={"scope": "platform", "auto_open_incidents": True},
    )
    assert diag2.status_code == 201
    assert diag2.get_json()["data"]["opened_incidents_count"] == 0

    inc_list = client.get("/api/v1/reports/governance/incidents?status=open", headers=admin_hdr)
    assert inc_list.status_code == 200
    incidents = inc_list.get_json()["data"]["items"]
    assert len(incidents) >= 2

    # Resolve one SLA breach incident
    res_inc = client.patch(
        f"/api/v1/reports/governance/incidents/{incidents[0]['id']}",
        headers=admin_hdr,
        json={"status": "resolved", "resolution_notes": "Replaced field battery and scheduled soil sampling."},
    )
    assert res_inc.status_code == 200
    assert res_inc.get_json()["data"]["status"] == "resolved"

    bundle = client.get("/api/v1/reports/governance/compliance-bundle", headers=admin_hdr)
    assert bundle.status_code == 200
    b_data = bundle.get_json()["data"]
    assert b_data["latest_quality_run"]["id"] == diag2.get_json()["data"]["id"]
    assert b_data["unresolved_sla_incidents"] == len(incidents) - 1


def test_migration_0044_upgrade_downgrade(tmp_path, monkeypatch):
    from agrimind import create_app

    db_file = tmp_path / "mig_0044.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    with isolated_app.app_context():
        command.upgrade(cfg, "20261208_0044")
        tables = set(inspect(create_engine(db_url)).get_table_names())
        assert "data_quality_check_runs" in tables
        assert "sla_breach_incidents" in tables

        command.downgrade(cfg, "20261208_0043")
        tables_after = set(inspect(create_engine(db_url)).get_table_names())
        assert "sla_breach_incidents" not in tables_after

        command.upgrade(cfg, "20261208_0044")
        assert "data_quality_check_runs" in set(inspect(create_engine(db_url)).get_table_names())
