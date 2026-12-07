"""Phase 3 PR 9 integration tests: Suppliers, Purchase Orders, atomic stock receive, and migration 0009."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_supplier_and_purchase_order_receive_updates_inventory(client, make_user, auth_headers):
    make_user("po.farmer@example.com", role_name="farmer", full_name="PO Farmer")
    make_user("po.other@example.com", role_name="farmer", full_name="Other Farmer")

    farmer_hdr = auth_headers("po.farmer@example.com")["headers"]
    other_hdr = auth_headers("po.other@example.com")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=farmer_hdr,
        json={"name": "Godavari Agro", "total_area_acres": 18.0, "district": "Karimnagar", "state": "Telangana"},
    ).get_json()["data"]["id"]

    seed_id = client.post(
        "/api/v1/inventory/seeds",
        headers=farmer_hdr,
        json={
            "farm_id": farm_id,
            "crop_name": "Maize",
            "variety_name": "NK-6240",
            "batch_number": "MZ-01",
            "quantity_on_hand": 10.0,
            "unit": "kg",
            "unit_cost": 180.0,
        },
    ).get_json()["data"]["id"]

    fert_id = client.post(
        "/api/v1/inventory/fertilizers",
        headers=farmer_hdr,
        json={
            "farm_id": farm_id,
            "product_name": "DAP 18-46-0",
            "category": "phosphatic",
            "npk_ratio": "18-46-0",
            "batch_number": "DAP-11",
            "quantity_on_hand": 25.0,
            "unit": "kg",
            "unit_cost": 28.0,
        },
    ).get_json()["data"]["id"]

    # Create supplier
    sup_res = client.post(
        "/api/v1/inventory/suppliers",
        headers=farmer_hdr,
        json={
            "farm_id": farm_id,
            "name": "Kisan Input Distributors",
            "contact_person": "Ramesh Kumar",
            "phone": "+91-9876543210",
            "supply_categories": "Seeds, Fertilizers",
            "rating": 4.6,
        },
    )
    assert sup_res.status_code == 201
    sup_id = sup_res.get_json()["data"]["id"]

    # Create PO linking both seed and fertilizer lots
    po_res = client.post(
        "/api/v1/inventory/purchase-orders",
        headers=farmer_hdr,
        json={
            "farm_id": farm_id,
            "supplier_id": sup_id,
            "order_date": "2026-12-06",
            "expected_delivery_date": "2026-12-10",
            "items": [
                {
                    "item_type": "seed",
                    "seed_item_id": seed_id,
                    "item_name": "Maize NK-6240",
                    "quantity": 30.0,
                    "unit": "kg",
                    "unit_price": 175.0,
                },
                {
                    "item_type": "fertilizer",
                    "fertilizer_item_id": fert_id,
                    "item_name": "DAP 18-46-0",
                    "quantity": 50.0,
                    "unit": "kg",
                    "unit_price": 27.0,
                },
            ],
        },
    )
    assert po_res.status_code == 201
    po = po_res.get_json()["data"]
    po_id = po["id"]
    assert po["status"] == "draft"
    assert po["total_amount"] == 6600.0

    # Submit -> Receive
    sub_res = client.post(f"/api/v1/inventory/purchase-orders/{po_id}/submit", headers=farmer_hdr)
    assert sub_res.status_code == 200
    assert sub_res.get_json()["data"]["status"] == "ordered"

    recv_res = client.post(f"/api/v1/inventory/purchase-orders/{po_id}/receive", headers=farmer_hdr)
    assert recv_res.status_code == 200
    assert recv_res.get_json()["data"]["status"] == "received"

    # Cannot cancel received PO
    assert client.post(f"/api/v1/inventory/purchase-orders/{po_id}/cancel", headers=farmer_hdr).status_code == 400

    # Stock balances incremented atomically: 10+30=40 seed, 25+50=75 fertilizer
    assert client.get(f"/api/v1/inventory/seeds/{seed_id}", headers=farmer_hdr).get_json()["data"]["quantity_on_hand"] == 40.0
    assert client.get(f"/api/v1/inventory/fertilizers/{fert_id}", headers=farmer_hdr).get_json()["data"]["quantity_on_hand"] == 75.0

    # Cross-farmer blocked
    assert client.get(f"/api/v1/inventory/purchase-orders/{po_id}", headers=other_hdr).status_code == 403


def test_procurement_migration_0009_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0009.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        engine = create_engine(db_url)
        command.upgrade(cfg, "20261207_0009")
        tables_up = set(inspect(engine).get_table_names())
        assert {"suppliers", "purchase_orders", "purchase_order_items"}.issubset(tables_up)

        command.downgrade(cfg, "20261207_0008")
        tables_down = set(inspect(engine).get_table_names())
        assert "purchase_order_items" not in tables_down
        assert "purchase_orders" not in tables_down
        assert "suppliers" not in tables_down
        assert "fertilizer_inventory_items" in tables_down

        command.upgrade(cfg, "head")
        engine.dispose()
        db.session.remove()
