"""Integration tests for Phase 6 Precision Field Scouting Missions & Observations."""

from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_scouting_mission_observations_submit_and_signoff_workflow(client, make_user, auth_headers):
    farmer = make_user("scout.farmer@agrimind.test", role_name="farmer")
    officer = make_user("scout.officer@agrimind.test", role_name="field_officer")
    admin_hdr = auth_headers_helper(make_user, auth_headers, "scout.admin@agrimind.test")
    farmer_hdr = auth_headers("scout.farmer@agrimind.test")["headers"]
    officer_hdr = auth_headers("scout.officer@agrimind.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=admin_hdr,
        json={
            "name": "Scout Hub Farm",
            "district": "Guntur",
            "state": "Andhra Pradesh",
            "total_area_acres": 15.0,
            "owner_id": farmer["id"],
            "assigned_officer_id": officer["id"],
        },
    ).get_json()["data"]["id"]

    plot_id = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=farmer_hdr,
        json={"name": "Chilli Plot", "area_acres": 5.0, "soil_type": "Black Cotton", "irrigation_type": "Drip"},
    ).get_json()["data"]["id"]

    zone_id = client.post(
        "/api/v1/precision/zones",
        headers=farmer_hdr,
        json={
            "plot_id": plot_id,
            "zone_code": "Z-SW",
            "zone_name": "Southwest Border",
            "geojson_polygon": {
                "type": "Polygon",
                "coordinates": [[[80.4, 16.3], [80.402, 16.3], [80.402, 16.302], [80.4, 16.302], [80.4, 16.3]]],
            },
        },
    ).get_json()["data"]["id"]

    mission_resp = client.post(
        "/api/v1/precision/scouting/missions",
        headers=farmer_hdr,
        json={
            "plot_id": plot_id,
            "assigned_scout_id": officer["id"],
            "title": "Thrips & Mite Border Survey",
            "target_focus": "pest_infestation",
            "scheduled_date": "2026-12-08",
            "priority": "high",
        },
    )
    assert mission_resp.status_code == 201
    mission_id = mission_resp.get_json()["data"]["id"]

    # Assigned Field Officer logs geotagged severity=4 finding on Z-SW zone
    obs_resp = client.post(
        f"/api/v1/precision/scouting/missions/{mission_id}/observations",
        headers=officer_hdr,
        json={
            "zone_id": zone_id,
            "category": "pest",
            "severity_score": 4,
            "affected_area_pct": 22.0,
            "latitude": 16.301,
            "longitude": 80.401,
            "recommended_intervention": "Deploy yellow sticky traps + neem emulsion.",
        },
    )
    assert obs_resp.status_code == 201
    assert obs_resp.get_json()["data"]["zone_code"] == "Z-SW"

    sub = client.post(
        f"/api/v1/precision/scouting/missions/{mission_id}/submit",
        headers=officer_hdr,
        json={"findings_summary": "Moderate thrips cluster near southern bund."},
    )
    assert sub.status_code == 200
    assert sub.get_json()["data"]["status"] == "submitted"

    sign = client.post(f"/api/v1/precision/scouting/missions/{mission_id}/signoff", headers=farmer_hdr)
    assert sign.status_code == 200
    assert sign.get_json()["data"]["status"] == "signed_off"

    analytics = client.get(f"/api/v1/precision/scouting/analytics?farm_id={farm_id}", headers=farmer_hdr).get_json()["data"]
    assert analytics["total_missions"] == 1
    assert analytics["signed_off_missions"] == 1
    assert analytics["high_severity_findings"] == 1


def auth_headers_helper(make_user, auth_headers, email):
    make_user(email, role_name="admin")
    return auth_headers(email)["headers"]


def test_scouting_migration_0036_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0036.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        eng = create_engine(db_url)
        command.upgrade(cfg, "20261208_0036")
        assert {"scouting_missions", "scouting_observations"}.issubset(set(inspect(eng).get_table_names()))

        command.downgrade(cfg, "20261208_0035")
        down_tables = set(inspect(eng).get_table_names())
        assert "scouting_observations" not in down_tables
        assert "variable_rate_prescriptions" in down_tables

        command.upgrade(cfg, "head")
        eng.dispose()
        db.session.remove()
