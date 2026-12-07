"""Phase 4 PR 24 integration tests: Agricultural logistics fleet, shipments, cold-chain checkpoints, and migration 0022."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_logistics_vehicle_dispatch_checkpoints_and_analytics(client, make_user, auth_headers):
    make_user("log.farmer@example.com", role_name="farmer", full_name="Dispatch Farmer")
    make_user("log.officer@example.com", role_name="field_officer", full_name="Hub Officer")
    farmer_hdr = auth_headers("log.farmer@example.com")["headers"]
    officer_hdr = auth_headers("log.officer@example.com")["headers"]

    # Register refrigerated vehicle
    veh_res = client.post(
        "/api/v1/logistics/vehicles",
        headers=officer_hdr,
        json={
            "registration_number": "MH-15-AG-4021",
            "vehicle_type": "refrigerated_van",
            "capacity_kg": 2500,
            "is_refrigerated": True,
            "driver_name": "Ramesh K",
            "driver_phone": "9876500112",
            "base_district": "Nashik",
            "rate_per_km": 24,
        },
    )
    assert veh_res.status_code == 201
    vid = veh_res.get_json()["data"]["id"]

    # Create shipment with cold chain
    shp_res = client.post(
        "/api/v1/logistics/shipments",
        headers=farmer_hdr,
        json={
            "vehicle_id": vid,
            "origin_location": "Nashik Grape Packhouse",
            "destination_location": "Mumbai APMC Cold Storage",
            "cargo_description": "Table Grapes Grade A",
            "cargo_weight_kg": 1400,
            "distance_km": 170,
            "requires_cold_chain": True,
            "target_temp_c": 4.0,
            "scheduled_pickup_at": "2026-12-08T08:00:00",
            "expected_delivery_at": "2026-12-08T15:00:00",
        },
    )
    assert shp_res.status_code == 201
    shp = shp_res.get_json()["data"]
    sid = shp["id"]
    assert shp["estimated_cost"] == 4080.0
    assert shp["checkpoint_count"] == 1

    # Add cold-chain checkpoint above target -> cold_chain_alert True, vehicle becomes on_trip
    cp1 = client.post(
        f"/api/v1/logistics/shipments/{sid}/checkpoints",
        headers=officer_hdr,
        json={
            "location_name": "Kasara Ghat Weighbridge",
            "checkpoint_status": "in_transit",
            "temperature_c": 6.2,
            "notes": "Temp slight spike at ghat climb",
            "recorded_at": "2026-12-08T10:30:00",
        },
    )
    assert cp1.status_code == 201
    assert cp1.get_json()["data"]["cold_chain_alert"] is True
    assert cp1.get_json()["data"]["status"] == "in_transit"

    # Verify vehicle marked on_trip
    vlist = client.get("/api/v1/logistics/vehicles", headers=officer_hdr).get_json()["data"]["items"]
    assert vlist[0]["status"] == "on_trip"

    # Deliver on time -> vehicle back to available & analytics reflects 100% on-time
    cp2 = client.post(
        f"/api/v1/logistics/shipments/{sid}/checkpoints",
        headers=officer_hdr,
        json={
            "location_name": "Mumbai APMC Bay 4",
            "checkpoint_status": "delivered",
            "temperature_c": 3.5,
            "notes": "Handed over to cold hub",
            "recorded_at": "2026-12-08T14:15:00",
        },
    )
    assert cp2.status_code == 201
    assert cp2.get_json()["data"]["status"] == "delivered"

    ana = client.get("/api/v1/logistics/analytics", headers=officer_hdr).get_json()["data"]
    assert ana["delivered_shipments"] == 1
    assert ana["on_time_rate_pct"] == 100.0
    assert ana["available_vehicles"] == 1


def test_logistics_migration_0022_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0022.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        engine = create_engine(db_url)
        command.upgrade(cfg, "20261207_0022")
        tables_up = set(inspect(engine).get_table_names())
        assert {"logistics_vehicles", "logistics_shipments", "shipment_checkpoints"}.issubset(tables_up)

        command.downgrade(cfg, "20261207_0021")
        tables_down = set(inspect(engine).get_table_names())
        assert "shipment_checkpoints" not in tables_down
        assert "logistics_shipments" not in tables_down
        assert "logistics_vehicles" not in tables_down
        assert "community_posts" in tables_down

        command.upgrade(cfg, "head")
        engine.dispose()
        db.session.remove()
