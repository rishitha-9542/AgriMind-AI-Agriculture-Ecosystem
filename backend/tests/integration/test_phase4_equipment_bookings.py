"""Phase 4 PR 12 integration tests: Equipment availability, conflict prevention, booking workflow, and migration 0011."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_equipment_booking_availability_overlap_and_workflow(client, make_user, auth_headers):
    make_user("bk.owner@example.com", role_name="farmer", full_name="Owner Farmer")
    make_user("bk.renter@example.com", role_name="farmer", full_name="Renter Farmer")
    make_user("bk.third@example.com", role_name="farmer", full_name="Third Farmer")

    owner_hdr = auth_headers("bk.owner@example.com")["headers"]
    renter_hdr = auth_headers("bk.renter@example.com")["headers"]
    third_hdr = auth_headers("bk.third@example.com")["headers"]

    asset_id = client.post(
        "/api/v1/equipment/assets",
        headers=owner_hdr,
        json={
            "name": "John Deere Combine Harvester",
            "category": "harvester",
            "hourly_rate": 1200.0,
            "daily_rate": 8000.0,
            "security_deposit": 10000.0,
            "hour_meter_reading": 150.0,
        },
    ).get_json()["data"]["id"]

    # Check quote & availability for 3 days (Dec 10-12 -> 3 * 8000 = 24000)
    avail_res = client.get(
        f"/api/v1/equipment/assets/{asset_id}/availability?start_date=2026-12-10&end_date=2026-12-12",
        headers=renter_hdr,
    )
    assert avail_res.status_code == 200
    avail = avail_res.get_json()["data"]
    assert avail["is_available"] is True
    assert avail["estimated_rental_amount"] == 24000.0

    # Renter requests booking
    bkg_res = client.post(
        "/api/v1/equipment/bookings",
        headers=renter_hdr,
        json={
            "equipment_id": asset_id,
            "rate_type": "daily",
            "start_date": "2026-12-10",
            "end_date": "2026-12-12",
            "purpose_notes": "Paddy harvesting",
        },
    )
    assert bkg_res.status_code == 201
    bkg_id = bkg_res.get_json()["data"]["id"]

    # Renter cannot approve own booking
    assert client.post(f"/api/v1/equipment/bookings/{bkg_id}/approve", headers=renter_hdr).status_code == 403

    # Owner approves booking
    app_res = client.post(f"/api/v1/equipment/bookings/{bkg_id}/approve", headers=owner_hdr)
    assert app_res.status_code == 200
    assert app_res.get_json()["data"]["status"] == "approved"

    # Overlapping booking by third farmer is rejected with 409 BOOKING_CONFLICT
    conflict_res = client.post(
        "/api/v1/equipment/bookings",
        headers=third_hdr,
        json={
            "equipment_id": asset_id,
            "rate_type": "daily",
            "start_date": "2026-12-11",
            "end_date": "2026-12-14",
        },
    )
    assert conflict_res.status_code == 409
    assert conflict_res.get_json()["code"] == "BOOKING_CONFLICT"

    # Dispatch booking sets status=active & start_meter_reading
    disp_res = client.post(
        f"/api/v1/equipment/bookings/{bkg_id}/dispatch",
        headers=owner_hdr,
        json={"start_meter_reading": 152.5},
    )
    assert disp_res.status_code == 200
    assert disp_res.get_json()["data"]["status"] == "active"
    assert disp_res.get_json()["data"]["start_meter_reading"] == 152.5


def test_equipment_booking_migration_0011_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0011.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        engine = create_engine(db_url)
        command.upgrade(cfg, "20261207_0011")
        assert "equipment_bookings" in set(inspect(engine).get_table_names())

        command.downgrade(cfg, "20261207_0010")
        tables_down = set(inspect(engine).get_table_names())
        assert "equipment_bookings" not in tables_down
        assert "equipment_assets" in tables_down

        command.upgrade(cfg, "head")
        engine.dispose()
        db.session.remove()
