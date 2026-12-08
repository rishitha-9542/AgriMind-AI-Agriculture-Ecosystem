"""Integration tests for Phase 7A PR #61: AI Recommendation & Disease Feedback Loop."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_ai_feedback_loop_accuracy_summary_and_rbac(client, make_user, auth_headers):
    make_user("fb.farmer@farm.test", role_name="farmer")
    make_user("fb.other@farm.test", role_name="farmer")
    hdr = auth_headers("fb.farmer@farm.test")["headers"]
    other_hdr = auth_headers("fb.other@farm.test")["headers"]

    rec_res = client.post(
        "/api/v1/ai/crop-recommend",
        headers=hdr,
        json={
            "nitrogen": 90,
            "phosphorus": 42,
            "potassium": 43,
            "ph": 6.5,
            "temperature_c": 24.5,
            "humidity_pct": 80,
            "rainfall_mm": 200,
        },
    )
    assert rec_res.status_code == 201
    rec_data = rec_res.get_json()["data"]
    rec_id = rec_data["id"]

    # Unauthorized other farmer cannot submit feedback for another farmer's recommendation
    assert (
        client.post(
            "/api/v1/ai/feedback",
            headers=other_hdr,
            json={"recommendation_id": rec_id, "rating_1_to_5": 5, "adoption_status": "adopted"},
        ).status_code
        == 403
    )

    fb = client.post(
        "/api/v1/ai/feedback",
        headers=hdr,
        json={
            "recommendation_id": rec_id,
            "rating_1_to_5": 5,
            "adoption_status": "adopted",
            "actual_crop_grown": rec_data["recommended_crop"],
            "actual_yield_kg_acre": 2040.5,
            "outcome_notes": "Followed NPK baseline; strong tillering observed.",
        },
    )
    assert fb.status_code == 201
    fb_data = fb.get_json()["data"]
    assert fb_data["feedback_target"] == "crop_recommendation"
    assert fb_data["rating_1_to_5"] == 5

    summary = client.get("/api/v1/ai/feedback/accuracy-summary", headers=hdr)
    assert summary.status_code == 200
    s = summary.get_json()["data"]
    assert s["total_feedback"] == 1
    assert s["avg_rating"] == 5.0
    assert s["adoption_rate_pct"] == 100.0
    assert s["crop_match_rate_pct"] == 100.0
    assert s["avg_realized_yield_kg_acre"] == 2040.5

    listed = client.get(f"/api/v1/ai/feedback?recommendation_id={rec_id}", headers=hdr)
    assert listed.status_code == 200
    assert len(listed.get_json()["data"]["items"]) == 1


def test_migration_0051_upgrade_downgrade(tmp_path, monkeypatch):
    from agrimind import create_app

    db_file = tmp_path / "mig_0051.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    with isolated_app.app_context():
        command.upgrade(cfg, "20261208_0051")
        assert "ai_recommendation_feedbacks" in set(inspect(create_engine(db_url)).get_table_names())

        command.downgrade(cfg, "20261208_0050")
        assert "ai_recommendation_feedbacks" not in set(inspect(create_engine(db_url)).get_table_names())

        command.upgrade(cfg, "20261208_0051")
        assert "ai_recommendation_feedbacks" in set(inspect(create_engine(db_url)).get_table_names())
