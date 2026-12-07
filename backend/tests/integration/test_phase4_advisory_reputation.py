"""Phase 4 PR 33 integration tests: Consultation follow-up tasks, Community reputation leaderboard & migration 0027."""

from datetime import date, timedelta
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_consultation_followups_and_community_leaderboard(client, make_user, auth_headers):
    make_user("adv33.farmer@example.com", role_name="farmer", full_name="Advisory Farmer")
    agro = make_user("adv33.agro@example.com", role_name="agronomist", full_name="Dr. Kiran Agro")
    farmer_hdr = auth_headers("adv33.farmer@example.com")["headers"]
    agro_hdr = auth_headers("adv33.agro@example.com")["headers"]

    # 1. Consultation follow-up task lifecycle
    con = client.post(
        "/api/v1/consultations",
        headers=farmer_hdr,
        json={
            "expert_id": agro["id"],
            "topic": "pest_control",
            "subject": "Whitefly outbreak",
            "description": "Heavy whitefly colony on cotton undersides.",
            "preferred_date": (date.today() + timedelta(days=1)).isoformat(),
        },
    )
    assert con.status_code == 201
    cid = con.get_json()["data"]["id"]

    fu = client.post(
        f"/api/v1/consultations/{cid}/followups",
        headers=agro_hdr,
        json={
            "task_title": "Spray Neem Oil 1500 ppm",
            "dosage_instruction": "3 ml/liter evening spray",
            "due_date": (date.today() + timedelta(days=2)).isoformat(),
        },
    )
    assert fu.status_code == 201
    tid = fu.get_json()["data"]["id"]

    done = client.post(f"/api/v1/consultations/followups/{tid}/complete", headers=farmer_hdr)
    assert done.status_code == 200
    assert done.get_json()["data"]["status"] == "completed"
    assert len(client.get(f"/api/v1/consultations/{cid}/followups", headers=farmer_hdr).get_json()["data"]) == 1

    # 2. Community contributor reputation leaderboard & stats
    post = client.post(
        "/api/v1/community/posts",
        headers=farmer_hdr,
        json={"category": "pests_diseases", "title": "Neem spray dilution?", "body": "Safe concentration for okra?", "crop_tag": "Okra"},
    )
    pid = post.get_json()["data"]["id"]
    client.post(f"/api/v1/community/posts/{pid}/upvote", headers=agro_hdr)
    client.post(f"/api/v1/community/posts/{pid}/replies", headers=agro_hdr, json={"body": "3 ml/L is ideal."})

    board = client.get("/api/v1/community/contributors", headers=farmer_hdr).get_json()["data"]
    assert board[0]["full_name"] == "Dr. Kiran Agro"
    assert board[0]["verified_answers_count"] == 1
    assert board[0]["reputation_score"] >= 20

    stats = client.get("/api/v1/community/stats", headers=farmer_hdr).get_json()["data"]
    assert stats["total_posts"] == 1
    assert stats["verified_answers"] == 1
    assert stats["top_crop_tags"][0]["crop_tag"] == "Okra"


def test_consultation_followups_migration_0027_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0027.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        engine = create_engine(db_url)
        command.upgrade(cfg, "20261207_0027")
        assert "consultation_followup_tasks" in set(inspect(engine).get_table_names())

        command.downgrade(cfg, "20261207_0026")
        tables_down = set(inspect(engine).get_table_names())
        assert "consultation_followup_tasks" not in tables_down
        assert "scheme_bookmarks" in tables_down

        command.upgrade(cfg, "head")
        engine.dispose()
        db.session.remove()
