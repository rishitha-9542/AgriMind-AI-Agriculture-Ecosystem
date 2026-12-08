"""Integration tests for Phase 7C PR #77: FPO cooperative pool payout settlements."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_fpo_pool_settlement_pro_rata_payouts_and_rbac(client, make_user, auth_headers):
    make_user("fpo.coord@farm.test", role_name="farmer")
    make_user("fpo.member@farm.test", role_name="farmer")
    coord_hdr = auth_headers("fpo.coord@farm.test")["headers"]
    member_hdr = auth_headers("fpo.member@farm.test")["headers"]

    farm_a = client.post(
        "/api/v1/farms",
        headers=coord_hdr,
        json={"name": "Coord Plot Farm", "district": "Nashik", "state": "Maharashtra", "total_area_acres": 8.0},
    ).get_json()["data"]["id"]
    farm_b = client.post(
        "/api/v1/farms",
        headers=member_hdr,
        json={"name": "Member Plot Farm", "district": "Nashik", "state": "Maharashtra", "total_area_acres": 6.0},
    ).get_json()["data"]["id"]

    pool_res = client.post(
        "/api/v1/marketplace/pools",
        headers=coord_hdr,
        json={
            "title": "Nashik Onion FPO Lot",
            "crop_name": "Onion",
            "district": "Nashik",
            "target_quantity_kg": 1000,
            "floor_price_per_kg": 25.0,
            "closing_date": "2026-12-28",
        },
    )
    assert pool_res.status_code == 201
    pool_id = pool_res.get_json()["data"]["id"]

    assert (
        client.post(
            f"/api/v1/marketplace/pools/{pool_id}/pledge",
            headers=coord_hdr,
            json={"farm_id": farm_a, "quantity_kg": 300},
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/api/v1/marketplace/pools/{pool_id}/pledge",
            headers=member_hdr,
            json={"farm_id": farm_b, "quantity_kg": 700},
        ).status_code
        == 200
    )

    # Non-coordinator cannot settle pool
    assert (
        client.post(
            f"/api/v1/marketplace/pools/{pool_id}/settle",
            headers=member_hdr,
            json={"buyer_name": "AgroMart", "final_price_per_kg": 30.0, "commission_pct": 2.0},
        ).status_code
        == 403
    )

    # Below floor price is rejected
    assert (
        client.post(
            f"/api/v1/marketplace/pools/{pool_id}/settle",
            headers=coord_hdr,
            json={"buyer_name": "AgroMart", "final_price_per_kg": 20.0, "commission_pct": 2.0},
        ).status_code
        == 400
    )

    # Valid settlement: 1000 kg @ 30.0 = 30000 gross, 2% fee = 600, net = 29400 (30% = 8820, 70% = 20580)
    settle_res = client.post(
        f"/api/v1/marketplace/pools/{pool_id}/settle",
        headers=coord_hdr,
        json={"buyer_name": "National Agro Buyer", "final_price_per_kg": 30.0, "commission_pct": 2.0},
    )
    assert settle_res.status_code == 201
    sd = settle_res.get_json()["data"]
    assert sd["gross_proceeds"] == 30000.0
    assert sd["commission_amount"] == 600.0
    assert sd["net_distributable_amount"] == 29400.0
    assert len(sd["member_payouts"]) == 2
    assert sd["member_payouts"][0]["net_payout"] == 8820.0
    assert sd["member_payouts"][1]["net_payout"] == 20580.0

    # Duplicate settlement rejected
    assert (
        client.post(
            f"/api/v1/marketplace/pools/{pool_id}/settle",
            headers=coord_hdr,
            json={"buyer_name": "National Agro Buyer", "final_price_per_kg": 30.0},
        ).status_code
        == 400
    )

    # Settlement appears in listing & member farm finance ledger received income transaction
    listed = client.get(f"/api/v1/marketplace/pools/settlements?pool_id={pool_id}", headers=member_hdr)
    assert listed.status_code == 200
    assert len(listed.get_json()["data"]["items"]) == 1

    txs = client.get(f"/api/v1/finance/transactions?farm_id={farm_b}", headers=member_hdr)
    assert txs.status_code == 200
    tx_items = txs.get_json()["data"]["items"]
    assert any(t["category"] == "cooperative_pool_payout" and float(t["amount"]) == 20580.0 for t in tx_items)


def test_migration_0061_upgrade_downgrade(tmp_path, monkeypatch):
    from agrimind import create_app

    db_file = tmp_path / "mig_0061.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    with isolated_app.app_context():
        command.upgrade(cfg, "20261208_0061")
        assert "cooperative_pool_settlements" in set(inspect(create_engine(db_url)).get_table_names())

        command.downgrade(cfg, "20261208_0060")
        assert "cooperative_pool_settlements" not in set(inspect(create_engine(db_url)).get_table_names())

        command.upgrade(cfg, "20261208_0061")
        assert "cooperative_pool_settlements" in set(inspect(create_engine(db_url)).get_table_names())
