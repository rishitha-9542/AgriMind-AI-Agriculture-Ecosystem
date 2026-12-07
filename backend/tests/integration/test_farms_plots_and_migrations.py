"""Integration tests for Farm CRUD, Plot CRUD, PlotHistory, RBAC access, and Alembic migrations."""

from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_farm_and_plot_crud_with_access_control(client, make_user, auth_headers):
    admin = make_user("admin@farm.test", role_name="admin")
    farmer_a = make_user("farmer_a@farm.test", role_name="farmer")
    make_user("farmer_b@farm.test", role_name="farmer")
    make_user("agro@farm.test", role_name="agronomist")
    officer = make_user("officer@farm.test", role_name="field_officer")

    admin_hdr = auth_headers("admin@farm.test")["headers"]
    a_hdr = auth_headers("farmer_a@farm.test")["headers"]
    b_hdr = auth_headers("farmer_b@farm.test")["headers"]
    agro_hdr = auth_headers("agro@farm.test")["headers"]
    officer_hdr = auth_headers("officer@farm.test")["headers"]

    # Farmer A creates a farm
    farm_resp = client.post(
        "/api/v1/farms",
        headers=a_hdr,
        json={
            "name": "Sunrise Acres",
            "district": "Pune",
            "state": "Maharashtra",
            "total_area_acres": 10.0,
            "primary_water_source": "Drip Borewell",
            "ownership_type": "owned",
        },
    )
    assert farm_resp.status_code == 201
    farm_id = farm_resp.get_json()["data"]["id"]
    assert farm_resp.get_json()["data"]["owner_id"] == farmer_a["id"]

    # Farmer B cannot view or edit Farmer A's farm
    assert client.get(f"/api/v1/farms/{farm_id}", headers=b_hdr).status_code == 403
    assert client.put(f"/api/v1/farms/{farm_id}", headers=b_hdr, json={"name": "Stolen"}).status_code == 403

    # Farmer A creates a plot inside Sunrise Acres
    plot_resp = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=a_hdr,
        json={
            "name": "North Block",
            "length_meters": 120,
            "width_meters": 80,
            "area_acres": 6.0,
            "soil_type": "Black Cotton",
            "irrigation_type": "Drip",
            "current_crop": "Sugarcane",
            "status": "active",
        },
    )
    assert plot_resp.status_code == 201
    plot_id = plot_resp.get_json()["data"]["id"]
    assert len(plot_resp.get_json()["data"]["history"]) == 1

    # Plot exceeding remaining farm capacity (4.0 acres left) is rejected
    over_resp = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=a_hdr,
        json={
            "name": "Too Big Block",
            "area_acres": 5.0,
            "soil_type": "Loamy",
            "irrigation_type": "Sprinkler",
        },
    )
    assert over_resp.status_code == 400
    assert over_resp.get_json()["code"] == "FARM_CAPACITY_EXCEEDED"

    # Agronomist can view farm and update crop advisory fields, but cannot delete plot
    assert client.get(f"/api/v1/farms/{farm_id}", headers=agro_hdr).status_code == 200
    agro_update = client.put(
        f"/api/v1/plots/{plot_id}",
        headers=agro_hdr,
        json={"current_crop": "Soybean", "change_notes": "Recommended crop rotation"},
    )
    assert agro_update.status_code == 200
    assert agro_update.get_json()["data"]["current_crop"] == "Soybean"
    assert len(agro_update.get_json()["data"]["history"]) == 2
    assert client.delete(f"/api/v1/plots/{plot_id}", headers=agro_hdr).status_code == 403

    # Field officer cannot modify unassigned farm, until Admin assigns them
    assert client.put(f"/api/v1/farms/{farm_id}", headers=officer_hdr, json={"village_or_city": "Baramati"}).status_code == 403
    assign_resp = client.put(
        f"/api/v1/farms/{farm_id}",
        headers=admin_hdr,
        json={"assigned_officer_id": officer["id"]},
    )
    assert assign_resp.status_code == 200
    assert assign_resp.get_json()["data"]["assigned_officer_id"] == officer["id"]
    assert (
        client.put(f"/api/v1/farms/{farm_id}", headers=officer_hdr, json={"village_or_city": "Baramati"}).status_code
        == 200
    )

    # Dashboard summary reflects farm & plot stats
    dash_resp = client.get("/api/v1/dashboard/summary", headers=a_hdr)
    assert dash_resp.status_code == 200
    assert dash_resp.get_json()["data"]["stats"]["total_farms"] == 1
    assert dash_resp.get_json()["data"]["stats"]["total_plots"] == 1

    # Farmer A deletes plot
    assert client.delete(f"/api/v1/plots/{plot_id}", headers=a_hdr).status_code == 200
    assert admin["id"] is not None


def test_alembic_upgrade_and_downgrade_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "alembic_test.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"

    backend_dir = Path(__file__).resolve().parents[2]
    alembic_ini = backend_dir / "migrations" / "alembic.ini"
    alembic_cfg = Config(str(alembic_ini))
    alembic_cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        command.upgrade(alembic_cfg, "head")
        engine = create_engine(db_url)
        tables_after_upgrade = set(inspect(engine).get_table_names())
        expected = {
            "roles",
            "users",
            "user_profiles",
            "refresh_tokens",
            "password_reset_tokens",
            "audit_logs",
            "farms",
            "farm_plots",
            "plot_histories",
        }
        assert expected.issubset(tables_after_upgrade)

        command.downgrade(alembic_cfg, "base")
        tables_after_downgrade = set(inspect(engine).get_table_names())
        assert expected.isdisjoint(tables_after_downgrade)

        command.upgrade(alembic_cfg, "head")
        engine.dispose()
        db.session.remove()
