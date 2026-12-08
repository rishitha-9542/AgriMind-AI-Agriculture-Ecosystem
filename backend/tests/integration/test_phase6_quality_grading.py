"""Integration tests for Phase 6 Post-Harvest Quality Assay & Milling Recovery."""

from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_quality_assay_grading_traceability_and_processing_run(client, make_user, auth_headers):
    make_user("quality@farm.test", role_name="farmer")
    hdr = auth_headers("quality@farm.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "Millhouse Estate", "district": "Indore", "state": "Madhya Pradesh", "total_area_acres": 14.0},
    ).get_json()["data"]["id"]

    # Create warehouse lot first to verify traceability custody chaining
    lot_res = client.post(
        "/api/v1/marketplace/storage-lots",
        headers=hdr,
        json={
            "farm_id": farm_id,
            "warehouse_name": "Indore Silo #2",
            "crop_name": "Soybean",
            "storage_mode": "cold_room",
            "quantity_kg": 4000,
            "target_temp_c": 18.0,
            "current_temp_c": 18.2,
            "humidity_pct": 52.0,
            "stored_at": "2026-12-08",
        },
    )
    assert lot_res.status_code == 201
    lot_data = lot_res.get_json()["data"]
    lot_id = lot_data["id"]

    # Record clean export-grade assay attached to lot
    assay_res = client.post(
        "/api/v1/quality/assays",
        headers=hdr,
        json={
            "farm_id": farm_id,
            "lot_id": lot_id,
            "crop_name": "Soybean",
            "standard_body": "Export-GlobalGAP",
            "moisture_pct": 11.2,
            "foreign_matter_pct": 0.2,
            "broken_grains_pct": 1.0,
            "weevil_damage_pct": 0.0,
            "aflatoxin_ppb": 1.5,
        },
    )
    assert assay_res.status_code == 201
    a_data = assay_res.get_json()["data"]
    assert a_data["computed_grade"] == "Export Grade"
    assert a_data["passed_certification"] is True
    assert len(a_data["certificate_hash"]) == 64

    # Verify TraceabilityEvent was appended to lot chain cleanly
    passport = client.get(f"/api/v1/marketplace/traceability/passport/{lot_data['batch_code']}", headers=hdr)
    assert passport.status_code == 200
    assert passport.get_json()["data"]["chain_valid"] is True

    # Invalid mass balance returns 400
    bad_run = client.post(
        "/api/v1/quality/processing-runs",
        headers=hdr,
        json={
            "farm_id": farm_id,
            "input_weight_kg": 1000,
            "output_primary_kg": 900,
            "byproduct_bran_husk_kg": 200,
        },
    )
    assert bad_run.status_code == 400

    # Valid processing run logs recovery & finance expense
    run_res = client.post(
        "/api/v1/quality/processing-runs",
        headers=hdr,
        json={
            "farm_id": farm_id,
            "lot_id": lot_id,
            "assay_id": a_data["id"],
            "facility_name": "Malwa Dal Mill",
            "process_type": "cleaned_graded",
            "input_weight_kg": 2000,
            "output_primary_kg": 1820,
            "byproduct_bran_husk_kg": 140,
            "processing_cost_inr": 2800,
            "record_expense": True,
        },
    )
    assert run_res.status_code == 201
    r_data = run_res.get_json()["data"]
    assert r_data["recovery_yield_pct"] == 91.0
    assert r_data["reject_loss_kg"] == 40.0
    assert r_data["finance_transaction_id"] is not None


def test_migration_0048_upgrade_downgrade(tmp_path, monkeypatch):
    from agrimind import create_app

    db_file = tmp_path / "mig_0048.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    with isolated_app.app_context():
        command.upgrade(cfg, "20261208_0048")
        tables = set(inspect(create_engine(db_url)).get_table_names())
        assert "grain_quality_assays" in tables
        assert "processing_batch_runs" in tables

        command.downgrade(cfg, "20261208_0047")
        tables_after = set(inspect(create_engine(db_url)).get_table_names())
        assert "grain_quality_assays" not in tables_after

        command.upgrade(cfg, "20261208_0048")
        assert "processing_batch_runs" in set(inspect(create_engine(db_url)).get_table_names())
