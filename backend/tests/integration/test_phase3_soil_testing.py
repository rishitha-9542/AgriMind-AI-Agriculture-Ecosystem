"""Integration tests for Phase 3 PR 1: Soil Testing database, reversible migration, and APIs."""

from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_soil_testing_migration_0003_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "phase3_soil_mig.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"

    backend_dir = Path(__file__).resolve().parents[2]
    alembic_cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        engine = create_engine(db_url)
        command.upgrade(alembic_cfg, "20261207_0003")
        assert "soil_tests" in set(inspect(engine).get_table_names())

        command.downgrade(alembic_cfg, "20261207_0002")
        tables_after = set(inspect(engine).get_table_names())
        assert "soil_tests" not in tables_after
        assert {"ml_models", "farms", "farm_plots"}.issubset(tables_after)

        command.upgrade(alembic_cfg, "head")
        engine.dispose()
        db.session.remove()


def test_soil_test_crud_permissions_and_health_rating(client, make_user, auth_headers):
    make_user("farmer1@soil.test", role_name="farmer")
    make_user("farmer2@soil.test", role_name="farmer")
    make_user("agro@soil.test", role_name="agronomist")

    f1_hdr = auth_headers("farmer1@soil.test")["headers"]
    f2_hdr = auth_headers("farmer2@soil.test")["headers"]
    agro_hdr = auth_headers("agro@soil.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=f1_hdr,
        json={"name": "Soil Farm", "district": "Nashik", "state": "Maharashtra", "total_area_acres": 8.0},
    ).get_json()["data"]["id"]
    plot_id = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=f1_hdr,
        json={"name": "East Plot", "area_acres": 3.0, "soil_type": "Black Cotton", "irrigation_type": "Drip"},
    ).get_json()["data"]["id"]

    # Create optimal soil test
    create_resp = client.post(
        "/api/v1/soil/tests",
        headers=f1_hdr,
        json={
            "plot_id": plot_id,
            "sample_date": "2026-12-01",
            "testing_method": "lab",
            "nitrogen_kg_ha": 85,
            "phosphorus_kg_ha": 45,
            "potassium_kg_ha": 65,
            "ph": 6.6,
            "ec_ds_m": 0.9,
            "organic_carbon_pct": 0.9,
            "zinc_ppm": 1.4,
        },
    )
    assert create_resp.status_code == 201
    test_data = create_resp.get_json()["data"]
    test_id = test_data["id"]
    assert test_data["sample_code"].startswith("SOIL-")
    assert test_data["health_rating"] == "optimal"
    assert test_data["soil_texture"] == "Black Cotton"

    # Cross-farmer isolation
    assert client.get(f"/api/v1/soil/tests/{test_id}", headers=f2_hdr).status_code == 403
    assert client.delete(f"/api/v1/soil/tests/{test_id}", headers=f2_hdr).status_code == 403
    assert client.get("/api/v1/soil/tests", headers=f2_hdr).get_json()["data"]["items"] == []

    # Agronomist can view & update test, rating recalculates to deficient/critical
    assert client.get(f"/api/v1/soil/tests/{test_id}", headers=agro_hdr).status_code == 200
    upd_resp = client.put(
        f"/api/v1/soil/tests/{test_id}",
        headers=agro_hdr,
        json={"nitrogen_kg_ha": 10, "phosphorus_kg_ha": 5, "potassium_kg_ha": 10, "ph": 4.5},
    )
    assert upd_resp.status_code == 200
    assert upd_resp.get_json()["data"]["health_rating"] in ("deficient", "critical")
    assert client.delete(f"/api/v1/soil/tests/{test_id}", headers=agro_hdr).status_code == 403

    # Farmer 1 deletes own soil test
    assert client.delete(f"/api/v1/soil/tests/{test_id}", headers=f1_hdr).status_code == 200
