"""Phase 4 PR 19 integration tests: Government schemes catalog CRUD, seeding, RBAC, and migration 0017."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_government_schemes_catalog_seed_and_rbac(client, make_user, auth_headers):
    make_user("sch.admin@example.com", role_name="admin", full_name="Scheme Admin")
    make_user("sch.farmer@example.com", role_name="farmer", full_name="Scheme Farmer")

    admin_hdr = auth_headers("sch.admin@example.com")["headers"]
    farmer_hdr = auth_headers("sch.farmer@example.com")["headers"]

    # Farmer cannot create or seed schemes (requires schemes:manage)
    assert (
        client.post(
            "/api/v1/schemes",
            headers=farmer_hdr,
            json={"title": "Test", "ministry_or_agency": "MoA", "description": "Testing permissions."},
        ).status_code
        == 403
    )

    # Admin seeds defaults cleanly & idempotently
    seed_res = client.post("/api/v1/schemes/seed-defaults", headers=admin_hdr)
    assert seed_res.status_code == 201
    assert seed_res.get_json()["data"]["seeded_count"] == 3

    seed_res2 = client.post("/api/v1/schemes/seed-defaults", headers=admin_hdr)
    assert seed_res2.status_code == 201
    assert seed_res2.get_json()["data"]["seeded_count"] == 0

    # Farmer queries micro-irrigation category
    res_list = client.get("/api/v1/schemes?category=micro_irrigation", headers=farmer_hdr).get_json()["data"]["items"]
    assert len(res_list) == 1
    assert res_list[0]["scheme_code"] == "PMKSY-PDMC"
    assert res_list[0]["subsidy_pct"] == 55.0


def test_schemes_migration_0017_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0017.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        engine = create_engine(db_url)
        command.upgrade(cfg, "20261207_0017")
        assert "government_schemes" in set(inspect(engine).get_table_names())

        command.downgrade(cfg, "20261207_0016")
        tables_down = set(inspect(engine).get_table_names())
        assert "government_schemes" not in tables_down
        assert "finance_transactions" in tables_down

        command.upgrade(cfg, "head")
        engine.dispose()
        db.session.remove()
