"""Phase 4 PR 20 integration tests: Scheme eligibility scoring, application submission, admin approval, and migration 0018."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_scheme_eligibility_application_and_review_workflow(client, make_user, auth_headers):
    make_user("elg.admin@example.com", role_name="admin", full_name="Scheme Admin")
    make_user("elg.farmer@example.com", role_name="farmer", full_name="Eligible Farmer")

    admin_hdr = auth_headers("elg.admin@example.com")["headers"]
    farmer_hdr = auth_headers("elg.farmer@example.com")["headers"]

    # Seed defaults -> includes PMKSY-PDMC requiring Drip or Sprinkler and 0.5-12.5 ac
    client.post("/api/v1/schemes/seed-defaults", headers=admin_hdr)
    schemes = client.get("/api/v1/schemes", headers=farmer_hdr).get_json()["data"]["items"]
    pmksy_id = next(s["id"] for s in schemes if s["scheme_code"] == "PMKSY-PDMC")

    # Farm without Drip plot fails eligibility
    farm_id = client.post(
        "/api/v1/farms",
        headers=farmer_hdr,
        json={"name": "Dryland Acres", "total_area_acres": 5.0, "district": "Solapur", "state": "Maharashtra"},
    ).get_json()["data"]["id"]

    inelig = client.get(f"/api/v1/schemes/{pmksy_id}/eligibility?farm_id={farm_id}", headers=farmer_hdr).get_json()["data"]
    assert inelig["eligible"] is False
    assert (
        client.post(
            "/api/v1/schemes/applications",
            headers=farmer_hdr,
            json={"scheme_id": pmksy_id, "farm_id": farm_id},
        ).status_code
        == 400
    )

    # Register Drip plot on farm -> now 100% eligible!
    client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=farmer_hdr,
        json={"name": "Orchard Block", "area_acres": 2.0, "soil_type": "Red", "irrigation_type": "Drip"},
    )
    elig = client.get(f"/api/v1/schemes/{pmksy_id}/eligibility?farm_id={farm_id}", headers=farmer_hdr).get_json()["data"]
    assert elig["eligible"] is True
    assert elig["eligibility_score"] == 100

    app_res = client.post(
        "/api/v1/schemes/applications",
        headers=farmer_hdr,
        json={"scheme_id": pmksy_id, "farm_id": farm_id, "submitted_documents": ["Aadhaar", "Drip Vendor Quotation"]},
    )
    assert app_res.status_code == 201
    app_id = app_res.get_json()["data"]["id"]

    # Duplicate application blocked
    assert (
        client.post(
            "/api/v1/schemes/applications",
            headers=farmer_hdr,
            json={"scheme_id": pmksy_id, "farm_id": farm_id},
        ).status_code
        == 409
    )

    # Admin approves & disburses subsidy
    rev = client.post(
        f"/api/v1/schemes/applications/{app_id}/review",
        headers=admin_hdr,
        json={"status": "disbursed", "approved_amount": 45000.0, "reviewer_notes": "DBT released."},
    )
    assert rev.status_code == 200
    assert rev.get_json()["data"]["status"] == "disbursed"
    assert rev.get_json()["data"]["approved_amount"] == 45000.0


def test_scheme_applications_migration_0018_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0018.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        engine = create_engine(db_url)
        command.upgrade(cfg, "20261207_0018")
        assert "scheme_applications" in set(inspect(engine).get_table_names())

        command.downgrade(cfg, "20261207_0017")
        tables_down = set(inspect(engine).get_table_names())
        assert "scheme_applications" not in tables_down
        assert "government_schemes" in tables_down

        command.upgrade(cfg, "head")
        engine.dispose()
        db.session.remove()
