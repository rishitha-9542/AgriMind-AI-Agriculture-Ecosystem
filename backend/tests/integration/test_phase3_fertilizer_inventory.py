"""Phase 3 PR 8 integration tests: Fertilizer inventory CRUD, field applications, alerts, and migration 0008."""

from datetime import timedelta
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

from agrimind.models.base import utcnow


def test_fertilizer_inventory_field_use_and_alerts(client, make_user, auth_headers):
    make_user("fert.farmer@example.com", role_name="farmer", full_name="Fert Farmer")
    make_user("fert.other@example.com", role_name="farmer", full_name="Other Farmer")

    farmer_hdr = auth_headers("fert.farmer@example.com")["headers"]
    other_hdr = auth_headers("fert.other@example.com")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=farmer_hdr,
        json={"name": "NutriYield Estate", "total_area_acres": 20.0, "district": "Nizamabad", "state": "Telangana"},
    ).get_json()["data"]["id"]

    plot_id = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=farmer_hdr,
        json={"name": "Maize Field B", "area_acres": 5.0, "soil_type": "Red", "irrigation_type": "Drip"},
    ).get_json()["data"]["id"]

    soon_expiry = (utcnow().date() + timedelta(days=10)).isoformat()

    create_res = client.post(
        "/api/v1/inventory/fertilizers",
        headers=farmer_hdr,
        json={
            "farm_id": farm_id,
            "product_name": "Neem Coated Urea",
            "category": "nitrogenous",
            "npk_ratio": "46-0-0",
            "manufacturer": "IFFCO",
            "batch_number": "UR-2026-88",
            "quantity_on_hand": 100.0,
            "unit": "kg",
            "reorder_level": 40.0,
            "unit_cost": 12.0,
            "hazard_level": "caution",
            "expiry_date": soon_expiry,
        },
    )
    assert create_res.status_code == 201
    fert = create_res.get_json()["data"]
    fid = fert["id"]
    assert fert["stock_status"] == "in_stock"
    assert fert["total_value"] == 1200.0

    # Apply 70 kg to field -> balance drops to 30 kg (low_stock)
    use_res = client.post(
        f"/api/v1/inventory/fertilizers/{fid}/adjust",
        headers=farmer_hdr,
        json={
            "transaction_type": "field_use",
            "quantity": 70.0,
            "plot_id": plot_id,
            "application_rate_kg_ha": 35.0,
            "notes": "Top dressing at knee-high stage.",
        },
    )
    assert use_res.status_code == 200
    assert use_res.get_json()["data"]["item"]["stock_status"] == "low_stock"
    assert use_res.get_json()["data"]["transaction"]["application_rate_kg_ha"] == 35.0

    # Verify alerts show both low_stock AND expiring soon
    alerts_res = client.get(f"/api/v1/inventory/alerts?farm_id={farm_id}", headers=farmer_hdr)
    assert alerts_res.status_code == 200
    alerts = alerts_res.get_json()["data"]
    assert len(alerts["low_or_out_of_stock"]) == 1
    assert len(alerts["expiring_or_expired"]) == 1

    # Unrelated farmer blocked
    assert client.get(f"/api/v1/inventory/fertilizers/{fid}", headers=other_hdr).status_code == 403


def test_fertilizer_inventory_migration_0008_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0008.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        engine = create_engine(db_url)
        command.upgrade(cfg, "20261207_0008")
        tables_up = set(inspect(engine).get_table_names())
        assert {"fertilizer_inventory_items", "fertilizer_transactions"}.issubset(tables_up)

        command.downgrade(cfg, "20261207_0007")
        tables_down = set(inspect(engine).get_table_names())
        assert "fertilizer_transactions" not in tables_down
        assert "fertilizer_inventory_items" not in tables_down
        assert "seed_inventory_items" in tables_down

        command.upgrade(cfg, "head")
        engine.dispose()
        db.session.remove()
