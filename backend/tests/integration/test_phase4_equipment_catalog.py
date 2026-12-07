"""Phase 4 PR 11 integration tests: Equipment catalog CRUD, maintenance logs, ownership RBAC, and migration 0010."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_equipment_catalog_crud_maintenance_and_rbac(client, make_user, auth_headers):
    make_user("eqp.owner@example.com", role_name="farmer", full_name="Tractor Owner")
    make_user("eqp.renter@example.com", role_name="farmer", full_name="Tractor Renter")
    make_user("eqp.agro@example.com", role_name="agronomist", full_name="Field Agronomist")

    owner_hdr = auth_headers("eqp.owner@example.com")["headers"]
    renter_hdr = auth_headers("eqp.renter@example.com")["headers"]
    agro_hdr = auth_headers("eqp.agro@example.com")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=owner_hdr,
        json={"name": "Deccan Machinery Farm", "total_area_acres": 30.0, "district": "Pune", "state": "Maharashtra"},
    ).get_json()["data"]["id"]

    # Create tractor asset
    create_res = client.post(
        "/api/v1/equipment/assets",
        headers=owner_hdr,
        json={
            "farm_id": farm_id,
            "name": "Mahindra Arjun Novo 605",
            "category": "tractor",
            "brand": "Mahindra",
            "model_number": "605 DI-i",
            "manufacturing_year": 2024,
            "horsepower": 57.0,
            "fuel_type": "Diesel",
            "hourly_rate": 650.0,
            "daily_rate": 4500.0,
            "security_deposit": 5000.0,
            "hour_meter_reading": 320.5,
            "operator_included": True,
        },
    )
    assert create_res.status_code == 201
    asset = create_res.get_json()["data"]
    aid = asset["id"]
    assert asset["availability_status"] == "available"
    assert asset["location_district"] == "Pune"

    # Agronomist can view catalog (equipment:read) but cannot register equipment -> 403 on create
    assert client.get("/api/v1/equipment/assets?category=tractor&district=Pune", headers=agro_hdr).status_code == 200
    assert (
        client.post(
            "/api/v1/equipment/assets",
            headers=agro_hdr,
            json={"name": "Sprayer", "hourly_rate": 100, "daily_rate": 700},
        ).status_code
        == 403
    )

    # Other farmer cannot edit or delete someone else's equipment
    assert (
        client.put(f"/api/v1/equipment/assets/{aid}", headers=renter_hdr, json={"daily_rate": 100.0}).status_code == 403
    )
    assert client.delete(f"/api/v1/equipment/assets/{aid}", headers=renter_hdr).status_code == 403

    # Owner logs maintenance -> updates hour meter & availability
    maint_res = client.post(
        f"/api/v1/equipment/assets/{aid}/maintenance",
        headers=owner_hdr,
        json={
            "service_date": "2026-12-06",
            "service_type": "500hr Hydraulic Filter & Engine Oil",
            "cost_amount": 3800.0,
            "meter_reading_at_service": 345.0,
            "new_condition": "excellent",
            "new_availability_status": "available",
            "next_service_due_hours": 600.0,
        },
    )
    assert maint_res.status_code == 201
    updated_asset = maint_res.get_json()["data"]["asset"]
    assert updated_asset["hour_meter_reading"] == 345.0
    assert updated_asset["condition"] == "excellent"

    # Filter catalog by max_daily_rate
    cheap_list = client.get("/api/v1/equipment/assets?max_daily_rate=3000", headers=renter_hdr).get_json()["data"]["items"]
    assert len(cheap_list) == 0


def test_equipment_migration_0010_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0010.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        engine = create_engine(db_url)
        command.upgrade(cfg, "20261207_0010")
        tables_up = set(inspect(engine).get_table_names())
        assert {"equipment_assets", "equipment_maintenance_logs"}.issubset(tables_up)

        command.downgrade(cfg, "20261207_0009")
        tables_down = set(inspect(engine).get_table_names())
        assert "equipment_maintenance_logs" not in tables_down
        assert "equipment_assets" not in tables_down
        assert "purchase_orders" in tables_down

        command.upgrade(cfg, "head")
        engine.dispose()
        db.session.remove()
