"""Integration tests for Phase 6 Crop Rotation Planner & Yield Sensitivity Engine."""

from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_rotation_recommendation_save_activate_and_yield_simulation(client, make_user, auth_headers):
    make_user("rot.farmer@agrimind.test", role_name="farmer")
    hdr = auth_headers("rot.farmer@agrimind.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "Indus Rotation Farm", "district": "Ludhiana", "state": "Punjab", "total_area_acres": 10.0},
    ).get_json()["data"]["id"]

    plot_id = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=hdr,
        json={
            "name": "Block B",
            "area_acres": 5.0,
            "soil_type": "Alluvial",
            "irrigation_type": "Canal",
            "current_crop": "Rice",
        },
    ).get_json()["data"]["id"]

    # Record verified soil baseline so rotation planner reads live NPK
    soil_resp = client.post(
        "/api/v1/soil/tests",
        headers=hdr,
        json={
            "plot_id": plot_id,
            "sample_date": "2026-12-01",
            "testing_method": "lab",
            "ph": 6.9,
            "nitrogen_kg_ha": 62.0,
            "phosphorus_kg_ha": 38.0,
            "potassium_kg_ha": 48.0,
        },
    )
    assert soil_resp.status_code == 201

    rec_resp = client.post("/api/v1/ai/rotation/recommend-sequence", headers=hdr, json={"plot_id": plot_id})
    assert rec_resp.status_code == 200
    rec = rec_resp.get_json()["data"]
    assert rec["rotation_score"] > 75.0
    assert rec["nitrogen_credit_kg_ha"] > 0
    assert len(rec["seasons"]) == 3

    # Diverse cereal-legume-legume rotation beats repeating Poaceae family
    diverse = client.post(
        "/api/v1/ai/rotation/plans",
        headers=hdr,
        json={
            "plot_id": plot_id,
            "plan_name": "Balanced Cereal-Pulse Plan",
            "crops": ["Rice", "Chickpea", "Mungbean"],
            "season_labels": ["Kharif", "Rabi", "Zaid"],
        },
    )
    monoculture = client.post(
        "/api/v1/ai/rotation/plans",
        headers=hdr,
        json={
            "plot_id": plot_id,
            "plan_name": "Cereal Monoculture Risk",
            "crops": ["Rice", "Wheat", "Maize"],
            "season_labels": ["Kharif", "Rabi", "Zaid"],
        },
    )
    assert diverse.status_code == 201
    assert monoculture.status_code == 201
    assert diverse.get_json()["data"]["rotation_score"] > monoculture.get_json()["data"]["rotation_score"]

    # Activate diverse plan -> applies Season 1 crop onto Plot + logs PlotHistory
    plan_id = diverse.get_json()["data"]["id"]
    act = client.post(f"/api/v1/ai/rotation/plans/{plan_id}/activate", headers=hdr, json={"apply_first_crop": True})
    assert act.status_code == 200
    assert act.get_json()["data"]["status"] == "active"

    # Stress-test yield sensitivity simulation
    sim = client.post(
        "/api/v1/ai/rotation/simulate-yield",
        headers=hdr,
        json={"crop_name": "Chickpea", "area_acres": 5.0, "rainfall_deviation_pct": -10, "market_price_shift_pct": 8},
    )
    assert sim.status_code == 200
    scenarios = sim.get_json()["data"]["scenarios"]
    assert len(scenarios) == 3
    assert scenarios[2]["expected_yield_t_ha"] > scenarios[0]["expected_yield_t_ha"]


def test_rotation_migration_0033_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0033.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        eng = create_engine(db_url)
        command.upgrade(cfg, "20261208_0033")
        assert {"crop_rotation_plans", "crop_rotation_seasons"}.issubset(set(inspect(eng).get_table_names()))

        command.downgrade(cfg, "20261208_0032")
        down_tables = set(inspect(eng).get_table_names())
        assert "crop_rotation_seasons" not in down_tables
        assert "climate_contingency_plans" in down_tables

        command.upgrade(cfg, "head")
        eng.dispose()
        db.session.remove()
