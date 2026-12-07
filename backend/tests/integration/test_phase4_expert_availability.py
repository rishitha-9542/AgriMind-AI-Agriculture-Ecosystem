"""Phase 4 PR 22 integration tests: Expert availability slots, consultation analytics, and migration 0020."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_expert_availability_slots_and_analytics(client, make_user, auth_headers):
    make_user("slot.agro@example.com", role_name="agronomist", full_name="Dr. Ravi Slot")
    make_user("slot.farmer@example.com", role_name="farmer", full_name="Slot Farmer")

    agro_hdr = auth_headers("slot.agro@example.com")["headers"]
    farmer_hdr = auth_headers("slot.farmer@example.com")["headers"]

    # Farmer cannot create availability slot (requires consultation:advise)
    assert (
        client.post(
            "/api/v1/consultations/slots",
            headers=farmer_hdr,
            json={"day_of_week": 1, "start_time": "09:00", "end_time": "12:00"},
        ).status_code
        == 403
    )

    # Agronomist creates Monday morning video slot
    slot_res = client.post(
        "/api/v1/consultations/slots",
        headers=agro_hdr,
        json={
            "day_of_week": 0,
            "start_time": "09:00",
            "end_time": "12:30",
            "consultation_mode": "video",
            "max_sessions_per_day": 6,
        },
    )
    assert slot_res.status_code == 201
    slot = slot_res.get_json()["data"]
    assert slot["day_name"] == "Monday"
    expert_id = slot["expert_id"]

    # Farmer fetches expert slots
    list_slots = client.get(f"/api/v1/consultations/experts/{expert_id}/slots", headers=farmer_hdr).get_json()["data"]["items"]
    assert len(list_slots) == 1
    assert list_slots[0]["start_time"] == "09:00"

    # Consultation created & rated -> analytics reflects it
    cid = client.post(
        "/api/v1/consultations",
        headers=farmer_hdr,
        json={
            "expert_id": expert_id,
            "topic": "soil_nutrition",
            "subject": "Soil zinc correction",
            "description": "Zinc measured at 0.4 ppm.",
            "preferred_date": "2026-12-14",
        },
    ).get_json()["data"]["id"]
    client.post(f"/api/v1/consultations/{cid}/rate", headers=farmer_hdr, json={"rating": 4})

    analytics = client.get("/api/v1/consultations/analytics", headers=farmer_hdr).get_json()["data"]
    assert analytics["total_consultations"] == 1
    assert analytics["avg_farmer_rating"] == 4.0
    assert analytics["topic_distribution"]["soil_nutrition"] == 1


def test_availability_migration_0020_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0020.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        engine = create_engine(db_url)
        command.upgrade(cfg, "20261207_0020")
        assert "expert_availability_slots" in set(inspect(engine).get_table_names())

        command.downgrade(cfg, "20261207_0019")
        tables_down = set(inspect(engine).get_table_names())
        assert "expert_availability_slots" not in tables_down
        assert "expert_consultations" in tables_down

        command.upgrade(cfg, "head")
        engine.dispose()
        db.session.remove()
