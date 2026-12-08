"""Integration tests for Phase 6 Seasonal Climate Resilience & Contingency Plans."""

from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_climate_resilience_assessment_and_contingency_workflow(client, make_user, auth_headers):
    make_user("resilience.farmer@agrimind.test", role_name="farmer")
    hdr = auth_headers("resilience.farmer@agrimind.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "Kaveri Basin Farm", "district": "Mandya", "state": "Karnataka", "total_area_acres": 5.0},
    ).get_json()["data"]["id"]

    # Add water budget so water buffer days compute from real data
    client.post(
        "/api/v1/irrigation/budgets",
        headers=hdr,
        json={
            "farm_id": farm_id,
            "water_source": "canal",
            "period_type": "seasonal",
            "period_start": "2026-11-01",
            "period_end": "2027-02-28",
            "allocated_liters": 250000.0,
        },
    )

    # Evaluate farm resilience for Zaid summer season
    eval_resp = client.post(
        "/api/v1/weather/resilience/assessments/evaluate",
        headers=hdr,
        json={"farm_id": farm_id, "season": "zaid", "assessment_year": 2026, "drainage_readiness_score": 80},
    )
    assert eval_resp.status_code == 201
    assessment = eval_resp.get_json()["data"]
    assert 0 <= assessment["resilience_score"] <= 100
    assert assessment["water_buffer_days"] > 0
    assert len(assessment["recommendations"]) >= 1

    playbooks = client.get("/api/v1/weather/resilience/playbooks", headers=hdr).get_json()["data"]["items"]
    assert len(playbooks) >= 3

    pb = playbooks[0]
    plan_resp = client.post(
        "/api/v1/weather/resilience/plans",
        headers=hdr,
        json={
            "assessment_id": assessment["id"],
            "farm_id": farm_id,
            "hazard_type": pb["hazard_type"],
            "title": pb["title"],
            "trigger_condition": pb["trigger_condition"],
            "action_checklist": pb["action_checklist"],
            "estimated_cost": pb["estimated_cost"],
        },
    )
    assert plan_resp.status_code == 201
    plan_id = plan_resp.get_json()["data"]["id"]

    act = client.post(
        f"/api/v1/weather/resilience/plans/{plan_id}/transition",
        headers=hdr,
        json={"status": "activated"},
    )
    assert act.status_code == 200
    assert act.get_json()["data"]["mitigation_status"] == "activated"
    assert act.get_json()["data"]["activated_at"] is not None

    comp = client.post(
        f"/api/v1/weather/resilience/plans/{plan_id}/transition",
        headers=hdr,
        json={"status": "completed", "outcome_notes": "Mulching completed cleanly."},
    )
    assert comp.status_code == 200
    assert comp.get_json()["data"]["mitigation_status"] == "completed"


def test_climate_resilience_migration_0032_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0032.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        eng = create_engine(db_url)
        command.upgrade(cfg, "20261208_0032")
        assert {"climate_risk_assessments", "climate_contingency_plans"}.issubset(
            set(inspect(eng).get_table_names())
        )

        command.downgrade(cfg, "20261208_0031")
        down_tables = set(inspect(eng).get_table_names())
        assert "climate_contingency_plans" not in down_tables
        assert "weather_observations" in down_tables

        command.upgrade(cfg, "head")
        eng.dispose()
        db.session.remove()
