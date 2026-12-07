"""Phase 4 PR 15 integration tests: Marketplace orders, atomic stock reservation, cancellation restore, and migration 0014."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_marketplace_order_checkout_lifecycle_and_stock_restore(client, make_user, auth_headers):
    make_user("ord.seller@example.com", role_name="farmer", full_name="Order Seller")
    make_user("ord.buyer@example.com", role_name="farmer", full_name="Order Buyer")

    seller_hdr = auth_headers("ord.seller@example.com")["headers"]
    buyer_hdr = auth_headers("ord.buyer@example.com")["headers"]

    lid = client.post(
        "/api/v1/marketplace/listings",
        headers=seller_hdr,
        json={
            "title": "Basmati 1121 Paddy",
            "crop_name": "Rice",
            "available_quantity": 200.0,
            "min_order_quantity": 25.0,
            "unit": "kg",
            "price_per_unit": 60.0,
        },
    ).get_json()["data"]["id"]

    # Seller cannot order own produce
    assert (
        client.post(
            "/api/v1/marketplace/orders",
            headers=seller_hdr,
            json={"items": [{"listing_id": lid, "quantity": 50.0}]},
        ).status_code
        == 400
    )

    # Buyer places order for 80 kg -> stock drops to 120 kg
    o1_res = client.post(
        "/api/v1/marketplace/orders",
        headers=buyer_hdr,
        json={
            "items": [{"listing_id": lid, "quantity": 80.0}],
            "delivery_fee": 200.0,
            "delivery_address": "APMC Yard Gate 2, Pune",
        },
    )
    assert o1_res.status_code == 201
    o1 = o1_res.get_json()["data"]
    assert o1["subtotal_amount"] == 4800.0
    assert o1["total_amount"] == 5000.0
    assert client.get(f"/api/v1/marketplace/listings/{lid}", headers=buyer_hdr).get_json()["data"]["available_quantity"] == 120.0

    # Cancel order 1 -> stock restores back to 200 kg
    cancel_res = client.post(
        f"/api/v1/marketplace/orders/{o1['id']}/transition",
        headers=buyer_hdr,
        json={"status": "cancelled"},
    )
    assert cancel_res.status_code == 200
    assert client.get(f"/api/v1/marketplace/listings/{lid}", headers=buyer_hdr).get_json()["data"]["available_quantity"] == 200.0

    # Buyer places full 200 kg order -> listing flips to sold_out
    o2_id = client.post(
        "/api/v1/marketplace/orders",
        headers=buyer_hdr,
        json={"items": [{"listing_id": lid, "quantity": 200.0}]},
    ).get_json()["data"]["id"]
    assert client.get(f"/api/v1/marketplace/listings/{lid}", headers=buyer_hdr).get_json()["data"]["status"] == "sold_out"

    # Buyer cannot confirm order -> seller advances confirmed -> packed -> dispatched -> delivered
    assert client.post(f"/api/v1/marketplace/orders/{o2_id}/transition", headers=buyer_hdr, json={"status": "confirmed"}).status_code == 403
    for next_status in ("confirmed", "packed", "dispatched", "delivered"):
        st_res = client.post(f"/api/v1/marketplace/orders/{o2_id}/transition", headers=seller_hdr, json={"status": next_status})
        assert st_res.status_code == 200
        assert st_res.get_json()["data"]["status"] == next_status


def test_marketplace_orders_migration_0014_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0014.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        engine = create_engine(db_url)
        command.upgrade(cfg, "20261207_0014")
        tables_up = set(inspect(engine).get_table_names())
        assert {"marketplace_orders", "marketplace_order_items"}.issubset(tables_up)

        command.downgrade(cfg, "20261207_0013")
        tables_down = set(inspect(engine).get_table_names())
        assert "marketplace_order_items" not in tables_down
        assert "marketplace_orders" not in tables_down
        assert "marketplace_listings" in tables_down

        command.upgrade(cfg, "head")
        engine.dispose()
        db.session.remove()
