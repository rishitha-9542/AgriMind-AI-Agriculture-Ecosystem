"""Phase 4 PR 23 integration tests: Community posts, upvotes, verified answers, and migration 0021."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_community_discussions_upvotes_and_verified_replies(client, make_user, auth_headers):
    make_user("comm.farmer@example.com", role_name="farmer", full_name="Forum Farmer")
    make_user("comm.agro@example.com", role_name="agronomist", full_name="Forum Agronomist")
    make_user("comm.peer@example.com", role_name="farmer", full_name="Peer Farmer")

    farmer_hdr = auth_headers("comm.farmer@example.com")["headers"]
    agro_hdr = auth_headers("comm.agro@example.com")["headers"]
    peer_hdr = auth_headers("comm.peer@example.com")["headers"]

    post_res = client.post(
        "/api/v1/community/posts",
        headers=farmer_hdr,
        json={
            "category": "soil_water",
            "title": "Best mulching material for summer drip tomatoes?",
            "body": "Looking for low-cost organic mulch options to keep soil moisture above 35%.",
            "crop_tag": "Tomato",
            "region_tag": "Nashik",
        },
    )
    assert post_res.status_code == 201
    pid = post_res.get_json()["data"]["id"]

    # Upvote toggle: +1 -> 0
    up1 = client.post(f"/api/v1/community/posts/{pid}/upvote", headers=peer_hdr).get_json()["data"]
    assert up1["upvoted"] is True and up1["upvotes_count"] == 1
    up2 = client.post(f"/api/v1/community/posts/{pid}/upvote", headers=peer_hdr).get_json()["data"]
    assert up2["upvoted"] is False and up2["upvotes_count"] == 0

    # Agronomist reply automatically flagged verified answer
    rep_res = client.post(
        f"/api/v1/community/posts/{pid}/replies",
        headers=agro_hdr,
        json={"body": "Paddy straw mulch at 5 cm thickness cuts evaporation by ~35%."},
    )
    assert rep_res.status_code == 201
    rid = rep_res.get_json()["data"]["id"]
    assert rep_res.get_json()["data"]["is_verified_answer"] is True

    # Peer farmer cannot accept answer on another's post
    assert client.post(f"/api/v1/community/posts/{pid}/replies/{rid}/accept", headers=peer_hdr).status_code == 403

    # Post author accepts answer -> post.is_resolved = True
    acc_res = client.post(f"/api/v1/community/posts/{pid}/replies/{rid}/accept", headers=farmer_hdr)
    assert acc_res.status_code == 200
    assert acc_res.get_json()["data"]["is_resolved"] is True
    assert acc_res.get_json()["data"]["replies_count"] == 1


def test_community_migration_0021_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0021.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        engine = create_engine(db_url)
        command.upgrade(cfg, "20261207_0021")
        tables_up = set(inspect(engine).get_table_names())
        assert {"community_posts", "community_replies", "community_reactions"}.issubset(tables_up)

        command.downgrade(cfg, "20261207_0020")
        tables_down = set(inspect(engine).get_table_names())
        assert "community_reactions" not in tables_down
        assert "community_replies" not in tables_down
        assert "community_posts" not in tables_down
        assert "expert_availability_slots" in tables_down

        command.upgrade(cfg, "head")
        engine.dispose()
        db.session.remove()
