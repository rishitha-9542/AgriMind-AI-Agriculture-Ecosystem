"""Phase 4 PR 34 integration tests: Cold-chain excursion alerts, freight estimator, analytics trends/benchmarks & migration 0028."""

from datetime import date
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_logistics_cold_alerts_estimator_and_analytics_trends(client, make_user, auth_headers):
    make_user("pr34.farmer@example.com", role_name="farmer", full_name="Cold Farmer")
    make_user("pr34.officer@example.com", role_name="field_officer", full_name="Hub Officer")
    farmer_hdr = auth_headers("pr34.farmer@example.com")["headers"]
    officer_hdr = auth_headers("pr34.officer@example.com")["headers"]

    farm = client.post(
        "/api/v1/farms",
        headers=farmer_hdr,
        json={"name": "Cold Chain Orchard", "district": "Nashik", "state": "Maharashtra", "total_area_acres": 6.0, "ownership_type": "owned"},
    )
    fid = farm.get_json()["data"]["id"]

    # Vehicle + Route Estimator
    veh = client.post(
        "/api/v1/logistics/vehicles",
        headers=officer_hdr,
        json={"registration_number": "MH-15-CC-0077", "vehicle_type": "refrigerated_van", "capacity_kg": 3000, "is_refrigerated": True, "driver_name": "Kisan", "rate_per_km": 22},
    )
    vid = veh.get_json()["data"]["id"]

    est = client.get("/api/v1/logistics/estimate?distance_km=100&cargo_weight_kg=1000&requires_cold_chain=true", headers=farmer_hdr).get_json()["data"]
    assert est["estimated_cost"] == 2200.0
    assert est["available_matching_vehicles"] == 1

    # Shipment -> Temperature Excursion +4C target vs 8C recorded -> Critical ColdChainAlert persisted
    shp = client.post(
        "/api/v1/logistics/shipments",
        headers=farmer_hdr,
        json={
            "vehicle_id": vid,
            "farm_id": fid,
            "origin_location": "Nashik Hub",
            "destination_location": "Mumbai Port",
            "cargo_description": "Table Grapes",
            "cargo_weight_kg": 1000,
            "distance_km": 100,
            "requires_cold_chain": True,
            "target_temp_c": 4.0,
            "scheduled_pickup_at": "2026-12-08T07:00:00",
        },
    )
    sid = shp.get_json()["data"]["id"]

    cp = client.post(
        f"/api/v1/logistics/shipments/{sid}/checkpoints",
        headers=officer_hdr,
        json={"location_name": "Igatpuri Toll", "checkpoint_status": "in_transit", "temperature_c": 8.0},
    )
    assert cp.status_code == 201 and cp.get_json()["data"]["cold_chain_alert"] is True

    alerts = client.get("/api/v1/logistics/alerts", headers=farmer_hdr).get_json()["data"]
    assert len(alerts) == 1
    assert alerts[0]["severity"] == "critical"
    assert alerts[0]["excursion_delta_c"] == 4.0

    ack = client.post(
        f"/api/v1/logistics/alerts/{alerts[0]['id']}/acknowledge",
        headers=officer_hdr,
        json={"resolution_notes": "Compressor restarted; temp stabilized"},
    )
    assert ack.status_code == 200 and ack.get_json()["data"]["status"] == "acknowledged"

    # Finance tx + Analytics Monthly Trends & Benchmarks
    client.post(
        "/api/v1/finance/transactions",
        headers=farmer_hdr,
        json={"farm_id": fid, "entry_type": "income", "category": "harvest_sale", "transaction_date": date.today().isoformat(), "amount": 80000},
    )
    client.post(
        "/api/v1/finance/transactions",
        headers=farmer_hdr,
        json={"farm_id": fid, "entry_type": "expense", "category": "seeds", "transaction_date": date.today().isoformat(), "amount": 20000},
    )

    trends = client.get("/api/v1/analytics/trends", headers=farmer_hdr).get_json()["data"]
    assert len(trends) >= 1 and trends[-1]["net_profit"] == 60000.0

    bench = client.get("/api/v1/analytics/benchmarks", headers=farmer_hdr).get_json()["data"]
    assert bench["farms_evaluated"] == 1
    assert bench["top_profit_farm"]["farm_name"] == "Cold Chain Orchard"


def test_logistics_alerts_migration_0028_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0028.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        engine = create_engine(db_url)
        command.upgrade(cfg, "20261207_0028")
        assert "logistics_cold_chain_alerts" in set(inspect(engine).get_table_names())

        command.downgrade(cfg, "20261207_0027")
        tables_down = set(inspect(engine).get_table_names())
        assert "logistics_cold_chain_alerts" not in tables_down
        assert "consultation_followup_tasks" in tables_down

        command.upgrade(cfg, "head")
        engine.dispose()
        db.session.remove()
