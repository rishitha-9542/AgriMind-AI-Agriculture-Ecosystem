"""Phase 4 PR 16 integration tests: Marketplace payments, farmer settlements, duplicate payment block, and migration 0015."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_marketplace_payment_and_farmer_payout_settlement(client, make_user, auth_headers):
    make_user("pay.seller@example.com", role_name="farmer", full_name="Pay Seller")
    make_user("pay.buyer@example.com", role_name="farmer", full_name="Pay Buyer")

    seller_hdr = auth_headers("pay.seller@example.com")["headers"]
    buyer_hdr = auth_headers("pay.buyer@example.com")["headers"]

    lid = client.post(
        "/api/v1/marketplace/listings",
        headers=seller_hdr,
        json={"title": "Durum Wheat", "crop_name": "Wheat", "available_quantity": 100.0, "price_per_unit": 50.0},
    ).get_json()["data"]["id"]

    oid = client.post(
        "/api/v1/marketplace/orders",
        headers=buyer_hdr,
        json={"items": [{"listing_id": lid, "quantity": 40.0}]},
    ).get_json()["data"]["id"]

    # Seller cannot pay buyer's order
    assert client.post(f"/api/v1/marketplace/orders/{oid}/pay", headers=seller_hdr, json={}).status_code == 403

    # Buyer pays Rs. 2000 -> 2% fee = 40 -> net_seller_payout = 1960
    pay_res = client.post(
        f"/api/v1/marketplace/orders/{oid}/pay",
        headers=buyer_hdr,
        json={"payment_method": "upi", "payment_reference": "UPI-MKT-4411"},
    )
    assert pay_res.status_code == 201
    pay = pay_res.get_json()["data"]
    pid = pay["id"]
    assert pay["gross_amount"] == 2000.0
    assert pay["platform_fee"] == 40.0
    assert pay["net_seller_payout"] == 1960.0
    assert pay["payment_status"] == "paid"

    # Duplicate payment rejected
    assert client.post(f"/api/v1/marketplace/orders/{oid}/pay", headers=buyer_hdr, json={}).status_code == 409

    # Buyer cannot settle payout; seller settles
    assert client.post(f"/api/v1/marketplace/payments/{pid}/settle", headers=buyer_hdr, json={}).status_code == 403
    set_res = client.post(
        f"/api/v1/marketplace/payments/{pid}/settle",
        headers=seller_hdr,
        json={"payout_reference": "IMPS-8821"},
    )
    assert set_res.status_code == 200
    assert set_res.get_json()["data"]["payment_status"] == "settled_to_farmer"


def test_marketplace_payments_migration_0015_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0015.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        engine = create_engine(db_url)
        command.upgrade(cfg, "20261207_0015")
        assert "marketplace_payments" in set(inspect(engine).get_table_names())

        command.downgrade(cfg, "20261207_0014")
        tables_down = set(inspect(engine).get_table_names())
        assert "marketplace_payments" not in tables_down
        assert "marketplace_orders" in tables_down

        command.upgrade(cfg, "head")
        engine.dispose()
        db.session.remove()
