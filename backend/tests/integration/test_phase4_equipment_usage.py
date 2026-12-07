"""Phase 4 PR 29 integration tests: Equipment daily usage logs, machine utilization ROI, invoice CSV, and migration 0023."""

from datetime import date, timedelta
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_equipment_usage_logs_utilization_and_invoice_csv(client, make_user, auth_headers):
    make_user("eqp29.owner@example.com", role_name="field_officer", full_name="Fleet Owner")
    make_user("eqp29.renter@example.com", role_name="farmer", full_name="Hiring Farmer")
    make_user("eqp29.outsider@example.com", role_name="farmer", full_name="Other Farmer")

    owner_hdr = auth_headers("eqp29.owner@example.com")["headers"]
    renter_hdr = auth_headers("eqp29.renter@example.com")["headers"]
    outsider_hdr = auth_headers("eqp29.outsider@example.com")["headers"]

    asset = client.post(
        "/api/v1/equipment/assets",
        headers=owner_hdr,
        json={"name": "Swaraj 855 FE", "category": "tractor", "hourly_rate": 500, "daily_rate": 3000, "security_deposit": 1000},
    )
    assert asset.status_code == 201
    aid = asset.get_json()["data"]["id"]

    start_d = (date.today() + timedelta(days=1)).isoformat()
    end_d = (date.today() + timedelta(days=2)).isoformat()
    bkg = client.post(
        "/api/v1/equipment/bookings",
        headers=renter_hdr,
        json={"equipment_id": aid, "rate_type": "daily", "start_date": start_d, "end_date": end_d},
    )
    assert bkg.status_code == 201
    bid = bkg.get_json()["data"]["id"]
    assert client.post(f"/api/v1/equipment/bookings/{bid}/approve", headers=owner_hdr).status_code == 200
    assert client.post(f"/api/v1/equipment/bookings/{bid}/dispatch", headers=owner_hdr, json={"start_meter_reading": 120.0}).status_code == 200

    # Outsider cannot log usage
    assert (
        client.post(
            f"/api/v1/equipment/bookings/{bid}/usage-logs",
            headers=outsider_hdr,
            json={"work_date": start_d, "operator_name": "Unauthorized", "hours_operated": 4},
        ).status_code
        == 403
    )

    # Renter logs daily usage -> updates hour meter to 126.5
    u1 = client.post(
        f"/api/v1/equipment/bookings/{bid}/usage-logs",
        headers=renter_hdr,
        json={
            "work_date": start_d,
            "operator_name": "Mahesh Driver",
            "hours_operated": 6.5,
            "acres_covered": 13.0,
            "fuel_consumed_liters": 26.0,
            "start_meter": 120.0,
            "end_meter": 126.5,
            "task_notes": "Deep ploughing Block C",
        },
    )
    assert u1.status_code == 201
    assert u1.get_json()["data"]["fuel_lph"] == 4.0

    # Return & settle -> export CSV invoice
    ret = client.post(
        f"/api/v1/equipment/bookings/{bid}/return",
        headers=owner_hdr,
        json={"return_date": end_d, "end_meter_reading": 126.5, "amount_paid": 6000},
    )
    assert ret.status_code == 200
    sid = ret.get_json()["data"]["settlement"]["id"]

    inv_csv = client.get(f"/api/v1/equipment/settlements/{sid}/invoice.csv", headers=renter_hdr)
    assert inv_csv.status_code == 200
    assert "Swaraj 855 FE" in inv_csv.get_data(as_text=True)

    # Utilization & ROI metrics
    util = client.get("/api/v1/equipment/utilization", headers=owner_hdr)
    assert util.status_code == 200
    rows = util.get_json()["data"]
    assert len(rows) == 1
    assert rows[0]["logged_hours"] == 6.5
    assert rows[0]["acres_per_hour"] == 2.0
    assert rows[0]["gross_rental_revenue"] > 0


def test_equipment_usage_migration_0023_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0023.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        engine = create_engine(db_url)
        command.upgrade(cfg, "20261207_0023")
        assert "equipment_usage_logs" in set(inspect(engine).get_table_names())

        command.downgrade(cfg, "20261207_0022")
        tables_down = set(inspect(engine).get_table_names())
        assert "equipment_usage_logs" not in tables_down
        assert "logistics_shipments" in tables_down

        command.upgrade(cfg, "head")
        engine.dispose()
        db.session.remove()
