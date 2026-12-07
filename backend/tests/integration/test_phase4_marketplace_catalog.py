"""Phase 4 PR 14 integration tests: Marketplace catalog CRUD, filtering, RBAC, and migration 0013."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_marketplace_catalog_crud_filters_and_rbac(client, make_user, auth_headers):
    make_user("mkt.seller@example.com", role_name="farmer", full_name="Seller Farmer")
    make_user("mkt.buyer@example.com", role_name="field_officer", full_name="Buyer Officer")
    make_user("mkt.agro@example.com", role_name="agronomist", full_name="Viewer Agronomist")

    seller_hdr = auth_headers("mkt.seller@example.com")["headers"]
    buyer_hdr = auth_headers("mkt.buyer@example.com")["headers"]
    agro_hdr = auth_headers("mkt.agro@example.com")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=seller_hdr,
        json={"name": "Sahyadri Organic Farm", "total_area_acres": 16.0, "district": "Nashik", "state": "Maharashtra"},
    ).get_json()["data"]["id"]

    # Seller publishes organic turmeric & standard wheat
    res1 = client.post(
        "/api/v1/marketplace/listings",
        headers=seller_hdr,
        json={
            "farm_id": farm_id,
            "title": "Organic Salem Turmeric Fingers",
            "crop_name": "Turmeric",
            "category": "spices",
            "quality_grade": "Export Grade",
            "is_organic_certified": True,
            "moisture_pct": 8.5,
            "available_quantity": 500.0,
            "min_order_quantity": 20.0,
            "unit": "kg",
            "price_per_unit": 145.0,
        },
    )
    assert res1.status_code == 201
    lid = res1.get_json()["data"]["id"]
    assert res1.get_json()["data"]["pickup_district"] == "Nashik"

    # Field Officer / Agronomist cannot publish listings (no marketplace:sell)
    assert (
        client.post(
            "/api/v1/marketplace/listings",
            headers=buyer_hdr,
            json={"title": "Test", "crop_name": "Rice", "available_quantity": 10, "price_per_unit": 50},
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/marketplace/listings",
            headers=agro_hdr,
            json={"title": "Test", "crop_name": "Rice", "available_quantity": 10, "price_per_unit": 50},
        ).status_code
        == 403
    )

    # Organic + district + max_price filtering works
    filtered = client.get(
        "/api/v1/marketplace/listings?organic_only=true&district=Nashik&max_price=160",
        headers=buyer_hdr,
    ).get_json()["data"]["items"]
    assert len(filtered) == 1
    assert filtered[0]["crop_name"] == "Turmeric"

    # Price drop below ceiling -> excluded
    assert len(client.get("/api/v1/marketplace/listings?max_price=100", headers=buyer_hdr).get_json()["data"]["items"]) == 0

    # Seller updates price
    upd = client.put(f"/api/v1/marketplace/listings/{lid}", headers=seller_hdr, json={"price_per_unit": 138.0})
    assert upd.status_code == 200
    assert upd.get_json()["data"]["price_per_unit"] == 138.0


def test_marketplace_migration_0013_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0013.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        engine = create_engine(db_url)
        command.upgrade(cfg, "20261207_0013")
        assert "marketplace_listings" in set(inspect(engine).get_table_names())

        command.downgrade(cfg, "20261207_0012")
        tables_down = set(inspect(engine).get_table_names())
        assert "marketplace_listings" not in tables_down
        assert "equipment_settlements" in tables_down

        command.upgrade(cfg, "head")
        engine.dispose()
        db.session.remove()
