"""Phase 4 PR 30 integration tests: Marketplace produce quality reviews, bulk price quotes, and migration 0024."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_marketplace_verified_reviews_and_bulk_price_negotiation(client, make_user, auth_headers):
    make_user("mkt30.seller@example.com", role_name="farmer", full_name="Seller Grower")
    make_user("mkt30.buyer@example.com", role_name="farmer", full_name="Wholesale Buyer")
    seller_hdr = auth_headers("mkt30.seller@example.com")["headers"]
    buyer_hdr = auth_headers("mkt30.buyer@example.com")["headers"]

    lst = client.post(
        "/api/v1/marketplace/listings",
        headers=seller_hdr,
        json={
            "title": "Grade A Alphonso Boxes",
            "crop_name": "Mango",
            "category": "fruits",
            "available_quantity": 300,
            "min_order_quantity": 25,
            "price_per_unit": 120,
        },
    )
    assert lst.status_code == 201
    lid = lst.get_json()["data"]["id"]

    # Seller cannot make offer or review own listing
    assert (
        client.post(
            f"/api/v1/marketplace/listings/{lid}/offers",
            headers=seller_hdr,
            json={"requested_quantity": 50, "offered_price_per_unit": 100},
        ).status_code
        == 403
    )

    # Buyer submits bulk offer at INR 105/unit for 100 units
    offer = client.post(
        f"/api/v1/marketplace/listings/{lid}/offers",
        headers=buyer_hdr,
        json={"requested_quantity": 100, "offered_price_per_unit": 105, "buyer_notes": "Bulk crate pickup"},
    )
    assert offer.status_code == 201
    oid = offer.get_json()["data"]["id"]

    # Seller counters at 110, then accepts -> materializes confirmed order & deducts stock (300 -> 200)
    ctr = client.post(
        f"/api/v1/marketplace/offers/{oid}/respond",
        headers=seller_hdr,
        json={"action": "countered", "counter_price_per_unit": 110, "seller_response": "Meet at 110"},
    )
    assert ctr.status_code == 200
    assert ctr.get_json()["data"]["offer"]["status"] == "countered"

    acc = client.post(
        f"/api/v1/marketplace/offers/{oid}/respond",
        headers=seller_hdr,
        json={"action": "accepted", "seller_response": "Deal confirmed"},
    )
    assert acc.status_code == 200
    body = acc.get_json()["data"]
    assert body["offer"]["status"] == "accepted"
    assert body["order"]["total_amount"] == 11000.0
    assert client.get(f"/api/v1/marketplace/listings/{lid}", headers=buyer_hdr).get_json()["data"]["available_quantity"] == 200.0

    # Buyer posts review -> flagged as is_verified_buyer True because order exists
    rev = client.post(
        f"/api/v1/marketplace/listings/{lid}/reviews",
        headers=buyer_hdr,
        json={"rating": 5, "freshness_score": 5, "comment": "Superb orchard packing and aroma."},
    )
    assert rev.status_code == 201
    assert rev.get_json()["data"]["is_verified_buyer"] is True

    revs = client.get(f"/api/v1/marketplace/listings/{lid}/reviews", headers=seller_hdr).get_json()["data"]
    assert revs["average_rating"] == 5.0
    assert revs["total_reviews"] == 1


def test_marketplace_extras_migration_0024_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0024.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        engine = create_engine(db_url)
        command.upgrade(cfg, "20261207_0024")
        assert {"marketplace_reviews", "marketplace_price_offers"}.issubset(set(inspect(engine).get_table_names()))

        command.downgrade(cfg, "20261207_0023")
        tables_down = set(inspect(engine).get_table_names())
        assert "marketplace_reviews" not in tables_down
        assert "marketplace_price_offers" not in tables_down
        assert "equipment_usage_logs" in tables_down

        command.upgrade(cfg, "head")
        engine.dispose()
        db.session.remove()
