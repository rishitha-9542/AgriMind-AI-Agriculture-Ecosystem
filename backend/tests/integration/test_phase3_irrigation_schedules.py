"""Phase 3 PR 4 integration tests: Irrigation scheduling CRUD, lifecycle transitions, RBAC, and migration 0005."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_irrigation_schedule_lifecycle_and_rbac(client, make_user, auth_headers):
    make_user("irr.farmer@example.com", role_name="farmer", full_name="Irrigation Farmer")
    make_user("irr.other@example.com", role_name="farmer", full_name="Other Farmer")

    farmer_hdr = auth_headers("irr.farmer@example.com")["headers"]
    other_hdr = auth_headers("irr.other@example.com")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=farmer_hdr,
        json={"name": "Canal Basin Farm", "total_area_acres": 15.0, "district": "Solapur", "state": "Maharashtra"},
    ).get_json()["data"]["id"]

    plot_id = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=farmer_hdr,
        json={"name": "South Orchard", "area_acres": 6.0, "soil_type": "Loamy", "irrigation_type": "Drip"},
    ).get_json()["data"]["id"]

    # Create active schedule
    create_res = client.post(
        "/api/v1/irrigation/schedules",
        headers=farmer_hdr,
        json={
            "plot_id": plot_id,
            "title": "Morning Drip Cycle",
            "crop_name": "Pomegranate",
            "irrigation_method": "Drip",
            "frequency": "every_3_days",
            "start_date": "2026-12-10",
            "end_date": "2026-12-20",
            "preferred_time": "06:30",
            "duration_minutes": 60,
            "planned_liters": 4200,
        },
    )
    assert create_res.status_code == 201
    sched = create_res.get_json()["data"]
    sid = sched["id"]
    assert sched["status"] == "active"
    assert sched["interval_days"] == 3
    assert sched["next_run_date"] == "2026-12-10"

    # Unrelated farmer blocked
    assert client.get(f"/api/v1/irrigation/schedules/{sid}", headers=other_hdr).status_code == 403

    # Pause & execute should fail while paused
    pause_res = client.post(f"/api/v1/irrigation/schedules/{sid}/pause", headers=farmer_hdr)
    assert pause_res.status_code == 200
    assert pause_res.get_json()["data"]["status"] == "paused"

    bad_exec = client.post(f"/api/v1/irrigation/schedules/{sid}/mark-executed", headers=farmer_hdr)
    assert bad_exec.status_code == 400

    # Resume and mark executed -> next_run_date advances by 3 days to 2026-12-13
    resume_res = client.post(f"/api/v1/irrigation/schedules/{sid}/resume", headers=farmer_hdr)
    assert resume_res.status_code == 200
    exec_res = client.post(f"/api/v1/irrigation/schedules/{sid}/mark-executed", headers=farmer_hdr)
    assert exec_res.status_code == 200
    assert exec_res.get_json()["data"]["next_run_date"] == "2026-12-13"

    # Complete schedule
    comp_res = client.post(f"/api/v1/irrigation/schedules/{sid}/complete", headers=farmer_hdr)
    assert comp_res.status_code == 200
    assert comp_res.get_json()["data"]["status"] == "completed"
    assert comp_res.get_json()["data"]["next_run_date"] is None

    # Delete schedule
    assert client.delete(f"/api/v1/irrigation/schedules/{sid}", headers=farmer_hdr).status_code == 200


def test_irrigation_migration_0005_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0005.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        engine = create_engine(db_url)
        command.upgrade(cfg, "20261207_0005")
        assert "irrigation_schedules" in inspect(engine).get_table_names()

        command.downgrade(cfg, "20261207_0004")
        tables_after = set(inspect(engine).get_table_names())
        assert "irrigation_schedules" not in tables_after
        assert "soil_lab_reports" in tables_after

        command.upgrade(cfg, "head")
        engine.dispose()
        db.session.remove()
