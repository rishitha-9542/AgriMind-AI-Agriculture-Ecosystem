"""Integration tests for Phase 6 Forward Contracts, FPO Pools & Mandi Price Parity."""

from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_forward_contract_fpo_pool_and_mandi_parity(client, make_user, auth_headers):
    make_user("buyer@contracts.test", role_name="farmer")
    make_user("seller@contracts.test", role_name="farmer")

    buyer_hdr = auth_headers("buyer@contracts.test")["headers"]
    seller_hdr = auth_headers("seller@contracts.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=seller_hdr,
        json={"name": "Deccan Producer Farm", "district": "Latur", "state": "Maharashtra", "total_area_acres": 10.0},
    ).get_json()["data"]["id"]

    # Record Mandi benchmark first (5000/qtl = 50.00/kg)
    mandi = client.post(
        "/api/v1/marketplace/mandi-benchmarks",
        headers=seller_hdr,
        json={
            "market_name": "Latur APMC",
            "district": "Latur",
            "state": "Maharashtra",
            "crop_name": "Soybean",
            "price_date": "2026-12-08",
            "min_price_quintal": 4700,
            "modal_price_quintal": 5000,
            "max_price_quintal": 5300,
        },
    )
    assert mandi.status_code == 201
    assert mandi.get_json()["data"]["modal_price_per_kg"] == 50.0

    # Buyer posts guaranteed 55/kg off-take contract (+10% premium over Mandi)
    ctr_resp = client.post(
        "/api/v1/marketplace/contracts",
        headers=buyer_hdr,
        json={
            "crop_name": "Soybean",
            "contracted_quantity_kg": 2000,
            "guaranteed_price_per_kg": 55.0,
            "advance_deposit_amount": 20000.0,
            "delivery_window_start": "2026-12-10",
            "delivery_window_end": "2027-01-15",
            "delivery_district": "Latur",
        },
    )
    assert ctr_resp.status_code == 201
    cid = ctr_resp.get_json()["data"]["id"]

    parity = client.get("/api/v1/marketplace/mandi-benchmarks/parity?crop_name=Soybean&offered_price_per_kg=55", headers=seller_hdr)
    assert parity.status_code == 200
    assert parity.get_json()["data"]["parity_premium_pct"] == 10.0

    assert client.post(f"/api/v1/marketplace/contracts/{cid}/accept", headers=seller_hdr, json={"farm_id": farm_id}).status_code == 200
    p1 = client.post(f"/api/v1/marketplace/contracts/{cid}/fulfill", headers=seller_hdr, json={"delivered_quantity_kg": 1200}).get_json()["data"]
    assert p1["status"] == "partially_fulfilled"
    p2 = client.post(f"/api/v1/marketplace/contracts/{cid}/fulfill", headers=seller_hdr, json={"delivered_quantity_kg": 800}).get_json()["data"]
    assert p2["status"] == "fulfilled"

    # FPO Cooperative Pool fills up to locked_buyer
    pool_id = client.post(
        "/api/v1/marketplace/pools",
        headers=buyer_hdr,
        json={
            "title": "Latur Collective Soybean Pool",
            "crop_name": "Soybean",
            "district": "Latur",
            "target_quantity_kg": 5000,
            "floor_price_per_kg": 53.0,
            "closing_date": "2026-12-25",
        },
    ).get_json()["data"]["id"]
    pledged = client.post(
        f"/api/v1/marketplace/pools/{pool_id}/pledge",
        headers=seller_hdr,
        json={"farm_id": farm_id, "quantity_kg": 5000},
    ).get_json()["data"]
    assert pledged["fill_pct"] == 100.0
    assert pledged["status"] == "locked_buyer"


def test_supply_contracts_migration_0040_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0040.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        eng = create_engine(db_url)
        command.upgrade(cfg, "20261208_0040")
        assert {"forward_contracts", "cooperative_pool_offers", "mandi_price_benchmarks"}.issubset(
            set(inspect(eng).get_table_names())
        )

        command.downgrade(cfg, "20261208_0039")
        down_tables = set(inspect(eng).get_table_names())
        assert "forward_contracts" not in down_tables
        assert "warehouse_storage_lots" in down_tables

        command.upgrade(cfg, "head")
        eng.dispose()
        db.session.remove()
