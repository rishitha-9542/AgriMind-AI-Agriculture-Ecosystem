"""Phase 4 PR 13 integration tests: Rental return inspection, overtime billing, deposit settlement, and migration 0012."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_equipment_return_settlement_and_deposit_reconciliation(client, make_user, auth_headers):
    make_user("ret.owner@example.com", role_name="farmer", full_name="Return Owner")
    make_user("ret.renter@example.com", role_name="farmer", full_name="Return Renter")

    owner_hdr = auth_headers("ret.owner@example.com")["headers"]
    renter_hdr = auth_headers("ret.renter@example.com")["headers"]

    asset_id = client.post(
        "/api/v1/equipment/assets",
        headers=owner_hdr,
        json={
            "name": "Kubota Rotavator Tractor",
            "category": "tractor",
            "hourly_rate": 500.0,
            "daily_rate": 3000.0,
            "security_deposit": 4000.0,
            "hour_meter_reading": 200.0,
        },
    ).get_json()["data"]["id"]

    # Book for 2 days (Dec 01 - Dec 02 -> base = 6000)
    bkg_id = client.post(
        "/api/v1/equipment/bookings",
        headers=renter_hdr,
        json={
            "equipment_id": asset_id,
            "rate_type": "daily",
            "start_date": "2026-12-01",
            "end_date": "2026-12-02",
        },
    ).get_json()["data"]["id"]

    assert client.post(f"/api/v1/equipment/bookings/{bkg_id}/approve", headers=owner_hdr).status_code == 200
    assert (
        client.post(
            f"/api/v1/equipment/bookings/{bkg_id}/dispatch",
            headers=owner_hdr,
            json={"start_meter_reading": 200.0},
        ).status_code
        == 200
    )

    # Return 1 day late (Dec 03 -> overtime = 3000), end meter 214.5 (+14.5 hrs), damage_fee = 500
    # gross = 6000 + 3000 + 500 = 9500; deposit = 4000 -> deposit_refunded = 3500; net_payable = 5500
    ret_res = client.post(
        f"/api/v1/equipment/bookings/{bkg_id}/return",
        headers=owner_hdr,
        json={
            "return_date": "2026-12-03",
            "end_meter_reading": 214.5,
            "damage_fee": 500.0,
            "payment_method": "upi",
            "payment_reference": "UPI-EQP-901",
            "return_condition": "good",
            "inspection_notes": "Minor hitch scratch repaired.",
        },
    )
    assert ret_res.status_code == 200
    payload = ret_res.get_json()["data"]
    assert payload["booking"]["status"] == "completed"
    settlement = payload["settlement"]
    assert settlement["actual_hours_used"] == 14.5
    assert settlement["overtime_charge"] == 3000.0
    assert settlement["deposit_refunded"] == 3500.0
    assert settlement["net_payable_amount"] == 5500.0
    assert settlement["settlement_status"] == "settled"

    # Asset restored to available with updated meter 214.5
    asset_after = client.get(f"/api/v1/equipment/assets/{asset_id}", headers=renter_hdr).get_json()["data"]
    assert asset_after["availability_status"] == "available"
    assert asset_after["hour_meter_reading"] == 214.5

    # Settlements visible to renter & owner
    renter_list = client.get("/api/v1/equipment/settlements", headers=renter_hdr).get_json()["data"]["items"]
    assert len(renter_list) == 1
    assert renter_list[0]["invoice_number"].startswith("RNT-")


def test_equipment_settlement_migration_0012_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0012.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        engine = create_engine(db_url)
        command.upgrade(cfg, "20261207_0012")
        assert "equipment_settlements" in set(inspect(engine).get_table_names())

        command.downgrade(cfg, "20261207_0011")
        tables_down = set(inspect(engine).get_table_names())
        assert "equipment_settlements" not in tables_down
        assert "equipment_bookings" in tables_down

        command.upgrade(cfg, "head")
        engine.dispose()
        db.session.remove()
