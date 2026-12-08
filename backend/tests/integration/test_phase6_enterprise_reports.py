"""Integration tests for Phase 6 Enterprise Reports, CSV Exports & Tenant Quotas."""

from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_enterprise_reports_rbac_snapshots_csv_and_quotas(client, make_user, auth_headers):
    make_user("farmer@ops.test", role_name="farmer")
    make_user("admin@ops.test", role_name="admin")

    farmer_hdr = auth_headers("farmer@ops.test")["headers"]
    admin_hdr = auth_headers("admin@ops.test")["headers"]

    # Farmers cannot access admin enterprise reports
    assert client.get("/api/v1/reports/definitions", headers=farmer_hdr).status_code == 403
    assert client.put("/api/v1/reports/quotas", headers=farmer_hdr, json={"max_farms": 999}).status_code == 403

    # Seed a farm & plot as farmer
    farm_id = client.post(
        "/api/v1/farms",
        headers=farmer_hdr,
        json={"name": "Ops Audit Estate", "district": "Solapur", "state": "Maharashtra", "total_area_acres": 15.0},
    ).get_json()["data"]["id"]
    client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=farmer_hdr,
        json={"name": "Audit Block 1", "area_acres": 5.0, "soil_type": "Black Cotton", "irrigation_type": "Drip"},
    )

    # Admin updates tenant quota and checks utilization
    quota_res = client.put(
        "/api/v1/reports/quotas",
        headers=admin_hdr,
        json={"tier_name": "cooperative_plus", "max_farms": 100, "max_plots": 500, "retention_days": 730},
    )
    assert quota_res.status_code == 200
    q_data = quota_res.get_json()["data"]
    assert q_data["quota"]["tier_name"] == "cooperative_plus"
    assert q_data["usage"]["farms"] >= 1

    # Create definition + run snapshot + export CSV
    def_res = client.post(
        "/api/v1/reports/definitions",
        headers=admin_hdr,
        json={
            "title": "District Farm Compliance Snapshot",
            "report_domain": "farm_compliance",
            "cadence": "weekly",
            "output_format": "csv",
        },
    )
    assert def_res.status_code == 201
    def_id = def_res.get_json()["data"]["id"]

    run_res = client.post("/api/v1/reports/run", headers=admin_hdr, json={"definition_id": def_id})
    assert run_res.status_code == 201
    run_data = run_res.get_json()["data"]
    assert run_data["row_count"] >= 1
    assert run_data["summary_metrics"]["avg_compliance_score_pct"] >= 40.0

    csv_res = client.get(f"/api/v1/reports/runs/{run_data['id']}/export", headers=admin_hdr)
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.content_type
    assert "Ops Audit Estate" in csv_res.get_data(as_text=True)

    runs_list = client.get("/api/v1/reports/runs", headers=admin_hdr)
    assert runs_list.status_code == 200
    assert len(runs_list.get_json()["data"]["items"]) == 1


def test_migration_0043_upgrade_downgrade(tmp_path, monkeypatch):
    from agrimind import create_app

    db_file = tmp_path / "mig_0043.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    with isolated_app.app_context():
        command.upgrade(cfg, "20261208_0043")
        tables = set(inspect(create_engine(db_url)).get_table_names())
        assert "report_definitions" in tables
        assert "generated_report_runs" in tables
        assert "organization_quotas" in tables

        command.downgrade(cfg, "20261208_0042")
        tables_after = set(inspect(create_engine(db_url)).get_table_names())
        assert "report_definitions" not in tables_after

        command.upgrade(cfg, "20261208_0043")
        assert "organization_quotas" in set(inspect(create_engine(db_url)).get_table_names())
