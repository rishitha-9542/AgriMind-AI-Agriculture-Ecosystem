"""Integration tests for Phase 6 Disease Outbreak Intelligence & FRAC Spray Protocols."""

from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_outbreak_alert_scan_and_frac_spray_protocol_lifecycle(client, make_user, auth_headers):
    make_user("outbreak.farmer@agrimind.test", role_name="farmer")
    hdr = auth_headers("outbreak.farmer@agrimind.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "Nashik Tomato Farm", "district": "Nashik", "state": "Maharashtra", "total_area_acres": 4.0},
    ).get_json()["data"]["id"]

    # Log humid weather first so weather_risk_factor & spray_window use farm climate
    client.post(
        "/api/v1/weather/observations",
        headers=hdr,
        json={
            "farm_id": farm_id,
            "observed_date": "2026-12-08",
            "temp_min_c": 18.0,
            "temp_max_c": 24.0,
            "humidity_pct": 85.0,
            "rainfall_mm": 0.0,
            "wind_speed_kmh": 6.0,
        },
    )

    alert_resp = client.post(
        "/api/v1/ai/disease-intel/outbreaks",
        headers=hdr,
        json={
            "farm_id": farm_id,
            "district": "Nashik",
            "state": "Maharashtra",
            "crop_name": "Tomato",
            "disease_name": "Late Blight",
            "confirmed_cases_count": 4,
        },
    )
    assert alert_resp.status_code == 201
    alert = alert_resp.get_json()["data"]
    assert alert["epidemic_risk_score"] >= 70.0
    assert alert["severity_tier"] in {"high", "critical"}

    # Generate FRAC rotation spray schedule and verify non-repeating FRAC modes
    proto_resp = client.post(
        "/api/v1/ai/disease-intel/protocols/generate",
        headers=hdr,
        json={
            "farm_id": farm_id,
            "outbreak_alert_id": alert["id"],
            "crop_name": "Tomato",
            "target_disease": "Late Blight",
        },
    )
    assert proto_resp.status_code == 201
    proto = proto_resp.get_json()["data"]
    assert proto["total_steps_count"] == 3
    assert len(set(proto["frac_codes_used"])) == 3

    step1 = client.post(f"/api/v1/ai/disease-intel/protocols/{proto['id']}/advance-step", headers=hdr).get_json()["data"]
    assert step1["completed_steps_count"] == 1
    assert step1["status"] == "in_progress"

    scan_resp = client.post("/api/v1/ai/disease-intel/outbreaks/scan", headers=hdr, json={"farm_id": farm_id})
    assert scan_resp.status_code == 200
    assert scan_resp.get_json()["data"]["district"] == "Nashik"


def test_disease_intel_migration_0034_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0034.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        eng = create_engine(db_url)
        command.upgrade(cfg, "20261208_0034")
        assert {"disease_outbreak_alerts", "preventive_spray_protocols"}.issubset(
            set(inspect(eng).get_table_names())
        )

        command.downgrade(cfg, "20261208_0033")
        down_tables = set(inspect(eng).get_table_names())
        assert "preventive_spray_protocols" not in down_tables
        assert "crop_rotation_plans" in down_tables

        command.upgrade(cfg, "head")
        eng.dispose()
        db.session.remove()
