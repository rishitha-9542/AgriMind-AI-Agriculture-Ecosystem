"""Phase 4 PR 32 integration tests: Scheme bookmarks, deadline alerts, multi-scheme eligibility matrix, doc checks & migration 0026."""

from datetime import date, timedelta
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_scheme_bookmarks_deadlines_matrix_and_doc_verification(client, make_user, auth_headers):
    make_user("sch32.admin@example.com", role_name="admin", full_name="Scheme Admin")
    make_user("sch32.farmer@example.com", role_name="farmer", full_name="Scheme Farmer")
    admin_hdr = auth_headers("sch32.admin@example.com")["headers"]
    farmer_hdr = auth_headers("sch32.farmer@example.com")["headers"]

    farm = client.post(
        "/api/v1/farms",
        headers=farmer_hdr,
        json={"name": "Drip Orchard", "district": "Nashik", "state": "Maharashtra", "total_area_acres": 3.5, "ownership_type": "owned"},
    )
    assert farm.status_code == 201
    fid = farm.get_json()["data"]["id"]

    deadline = (date.today() + timedelta(days=15)).isoformat()
    sch = client.post(
        "/api/v1/schemes",
        headers=admin_hdr,
        json={
            "scheme_code": "SOLAR-PUMP-26",
            "title": "Kusum Solar Pump Grant",
            "category": "mechanization",
            "ministry_or_agency": "MNRE",
            "state_scope": "All India",
            "subsidy_pct": 60,
            "max_benefit_amount": 95000,
            "min_land_acres": 1.0,
            "application_deadline": deadline,
            "description": "60% solar pump subsidy for farms >= 1 acre.",
        },
    )
    assert sch.status_code == 201
    sid = sch.get_json()["data"]["id"]

    # Bookmark toggle on -> list -> off
    bm_on = client.post(f"/api/v1/schemes/{sid}/bookmark", headers=farmer_hdr, json={"reminder_notes": "Submit 7/12 extract"})
    assert bm_on.status_code == 200 and bm_on.get_json()["data"]["bookmarked"] is True
    assert len(client.get("/api/v1/schemes/bookmarks", headers=farmer_hdr).get_json()["data"]) == 1
    bm_off = client.post(f"/api/v1/schemes/{sid}/bookmark", headers=farmer_hdr, json={})
    assert bm_off.get_json()["data"]["bookmarked"] is False

    # Deadlines feed shows SOLAR-PUMP-26 with 15 days remaining
    dl = client.get("/api/v1/schemes/deadlines?within_days=30", headers=farmer_hdr).get_json()["data"]
    assert len(dl) == 1
    assert dl[0]["days_remaining"] == 15

    # Eligibility matrix scores the farm across all active schemes
    mx = client.get(f"/api/v1/schemes/eligibility-matrix?farm_id={fid}", headers=farmer_hdr).get_json()["data"]
    assert len(mx) >= 1 and mx[0]["eligible"] is True

    # Apply & Admin verifies submitted documents checklist
    app = client.post(
        "/api/v1/schemes/applications",
        headers=farmer_hdr,
        json={"scheme_id": sid, "farm_id": fid, "requested_benefit_amount": 90000},
    )
    assert app.status_code == 201
    aid = app.get_json()["data"]["id"]

    docs = client.post(
        f"/api/v1/schemes/applications/{aid}/documents",
        headers=admin_hdr,
        json={"documents": [{"document_name": "Land 7/12 Extract", "is_verified": True, "notes": "Matched survey #42"}]},
    )
    assert docs.status_code == 201
    assert docs.get_json()["data"][0]["document_name"] == "Land 7/12 Extract"


def test_schemes_extras_migration_0026_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0026.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        engine = create_engine(db_url)
        command.upgrade(cfg, "20261207_0026")
        assert {"scheme_bookmarks", "scheme_document_checks"}.issubset(set(inspect(engine).get_table_names()))

        command.downgrade(cfg, "20261207_0025")
        tables_down = set(inspect(engine).get_table_names())
        assert "scheme_document_checks" not in tables_down
        assert "scheme_bookmarks" not in tables_down
        assert "farm_loans" in tables_down

        command.upgrade(cfg, "head")
        engine.dispose()
        db.session.remove()
