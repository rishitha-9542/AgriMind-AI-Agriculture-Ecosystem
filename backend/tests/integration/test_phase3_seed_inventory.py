"""Phase 3 PR 7 integration tests: Seed inventory CRUD, plot sowing deductions, RBAC, and migration 0007."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_seed_inventory_stock_adjustments_and_isolation(client, make_user, auth_headers):
    make_user("seed.farmer@example.com", role_name="farmer", full_name="Seed Farmer")
    make_user("seed.agro@example.com", role_name="agronomist", full_name="Seed Agronomist")
    make_user("seed.other@example.com", role_name="farmer", full_name="Other Farmer")

    farmer_hdr = auth_headers("seed.farmer@example.com")["headers"]
    agro_hdr = auth_headers("seed.agro@example.com")["headers"]
    other_hdr = auth_headers("seed.other@example.com")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=farmer_hdr,
        json={"name": "Kaveri Seeds Farm", "total_area_acres": 14.0, "district": "Guntur", "state": "Andhra Pradesh"},
    ).get_json()["data"]["id"]

    plot_id = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=farmer_hdr,
        json={"name": "Paddy Block 1", "area_acres": 5.0, "soil_type": "Alluvial", "irrigation_type": "Canal"},
    ).get_json()["data"]["id"]

    # Create seed stock lot (50 kg, reorder level 15 kg)
    create_res = client.post(
        "/api/v1/inventory/seeds",
        headers=farmer_hdr,
        json={
            "farm_id": farm_id,
            "crop_name": "Rice",
            "variety_name": "BPT-5204 Samba Mahsuri",
            "batch_number": "BATCH-2026-R9",
            "quantity_on_hand": 50.0,
            "unit": "kg",
            "reorder_level": 15.0,
            "unit_cost": 65.0,
            "germination_rate_pct": 92.5,
            "is_treated": True,
            "treatment_chemical": "Carbendazim",
            "expiry_date": "2027-08-31",
            "storage_location": "Granary Shed A",
        },
    )
    assert create_res.status_code == 201
    seed = create_res.get_json()["data"]
    sid = seed["id"]
    assert seed["stock_status"] == "in_stock"
    assert seed["total_value"] == 3250.0

    # Agronomist has inventory:read but NOT inventory:manage -> cannot adjust stock
    assert (
        client.post(
            f"/api/v1/inventory/seeds/{sid}/adjust",
            headers=agro_hdr,
            json={"transaction_type": "sowing_issue", "quantity": 10.0},
        ).status_code
        == 403
    )

    # Issue 40 kg for sowing -> balance drops to 10 kg (low_stock)
    issue_res = client.post(
        f"/api/v1/inventory/seeds/{sid}/adjust",
        headers=farmer_hdr,
        json={
            "transaction_type": "sowing_issue",
            "quantity": 40.0,
            "plot_id": plot_id,
            "notes": "Kharif nursery sowing",
        },
    )
    assert issue_res.status_code == 200
    adj_data = issue_res.get_json()["data"]
    assert adj_data["item"]["quantity_on_hand"] == 10.0
    assert adj_data["item"]["stock_status"] == "low_stock"
    assert adj_data["transaction"]["quantity_delta"] == -40.0
    assert adj_data["transaction"]["plot_name"] == "Paddy Block 1"

    # Reject over-allocation (request 20 kg when only 10 kg on hand)
    over_res = client.post(
        f"/api/v1/inventory/seeds/{sid}/adjust",
        headers=farmer_hdr,
        json={"transaction_type": "sowing_issue", "quantity": 20.0},
    )
    assert over_res.status_code == 400
    assert over_res.get_json()["code"] == "INSUFFICIENT_STOCK"

    # Filter low_stock & verify transactions ledger
    low_list = client.get("/api/v1/inventory/seeds?stock_status=low_stock", headers=farmer_hdr).get_json()["data"]["items"]
    assert len(low_list) == 1

    tx_list = client.get(f"/api/v1/inventory/seeds/{sid}/transactions", headers=farmer_hdr).get_json()["data"]["items"]
    assert len(tx_list) == 2

    # Cross-farmer isolation
    assert client.get(f"/api/v1/inventory/seeds/{sid}", headers=other_hdr).status_code == 403


def test_seed_inventory_migration_0007_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0007.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        engine = create_engine(db_url)
        command.upgrade(cfg, "20261207_0007")
        tables_up = set(inspect(engine).get_table_names())
        assert {"seed_inventory_items", "seed_transactions"}.issubset(tables_up)

        command.downgrade(cfg, "20261207_0006")
        tables_down = set(inspect(engine).get_table_names())
        assert "seed_transactions" not in tables_down
        assert "seed_inventory_items" not in tables_down
        assert "water_budgets" in tables_down

        command.upgrade(cfg, "head")
        engine.dispose()
        db.session.remove()
