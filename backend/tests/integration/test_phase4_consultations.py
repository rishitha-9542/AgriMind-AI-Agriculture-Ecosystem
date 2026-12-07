"""Phase 4 PR 21 integration tests: Expert consultation booking, messaging, resolution, and migration 0019."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_consultation_booking_messaging_and_resolution(client, make_user, auth_headers):
    make_user("con.farmer@example.com", role_name="farmer", full_name="Con Farmer")
    make_user("con.agro@example.com", role_name="agronomist", full_name="Dr. Anita Agro")
    make_user("con.other@example.com", role_name="farmer", full_name="Other Farmer")

    farmer_hdr = auth_headers("con.farmer@example.com")["headers"]
    agro_hdr = auth_headers("con.agro@example.com")["headers"]
    other_hdr = auth_headers("con.other@example.com")["headers"]

    # Farmer fetches experts directory
    experts = client.get("/api/v1/consultations/experts", headers=farmer_hdr).get_json()["data"]["items"]
    expert_id = next(e["id"] for e in experts if e["full_name"] == "Dr. Anita Agro")

    # Farmer requests consultation
    create_res = client.post(
        "/api/v1/consultations",
        headers=farmer_hdr,
        json={
            "expert_id": expert_id,
            "topic": "crop_disease",
            "mode": "chat",
            "subject": "Yellow rust spots on wheat flag leaves",
            "description": "Noticed yellow linear pustules on 15% of plot leaves.",
            "preferred_date": "2026-12-12",
            "preferred_time": "11:00",
        },
    )
    assert create_res.status_code == 201
    cid = create_res.get_json()["data"]["id"]

    # Unrelated farmer cannot inspect consultation
    assert client.get(f"/api/v1/consultations/{cid}", headers=other_hdr).status_code == 403

    # Farmer & Agronomist exchange threaded messages
    assert (
        client.post(
            f"/api/v1/consultations/{cid}/messages",
            headers=farmer_hdr,
            json={"message_text": "Humidity was 85% this week."},
        ).status_code
        == 201
    )
    msg2 = client.post(
        f"/api/v1/consultations/{cid}/messages",
        headers=agro_hdr,
        json={"message_text": "Apply Propiconazole 25 EC @ 1 ml/L water.", "is_prescription": True},
    )
    assert msg2.status_code == 201
    assert msg2.get_json()["data"]["is_prescription"] is True

    # Farmer cannot resolve own consultation; agronomist resolves
    assert (
        client.post(
            f"/api/v1/consultations/{cid}/resolve",
            headers=farmer_hdr,
            json={"diagnosis_summary": "Self", "prescription_notes": "None"},
        ).status_code
        == 403
    )
    res_res = client.post(
        f"/api/v1/consultations/{cid}/resolve",
        headers=agro_hdr,
        json={
            "diagnosis_summary": "Confirmed Wheat Stripe Rust (Puccinia striiformis).",
            "prescription_notes": "Foliar spray Propiconazole 25 EC and inspect again after 10 days.",
        },
    )
    assert res_res.status_code == 200
    assert res_res.get_json()["data"]["status"] == "resolved"
    assert res_res.get_json()["data"]["message_count"] == 2

    # Farmer rates consultation 5 stars
    rate_res = client.post(f"/api/v1/consultations/{cid}/rate", headers=farmer_hdr, json={"rating": 5})
    assert rate_res.status_code == 200
    assert rate_res.get_json()["data"]["farmer_rating"] == 5


def test_consultation_migration_0019_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0019.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        engine = create_engine(db_url)
        command.upgrade(cfg, "20261207_0019")
        tables_up = set(inspect(engine).get_table_names())
        assert {"expert_consultations", "consultation_messages"}.issubset(tables_up)

        command.downgrade(cfg, "20261207_0018")
        tables_down = set(inspect(engine).get_table_names())
        assert "consultation_messages" not in tables_down
        assert "expert_consultations" not in tables_down
        assert "scheme_applications" in tables_down

        command.upgrade(cfg, "head")
        engine.dispose()
        db.session.remove()
