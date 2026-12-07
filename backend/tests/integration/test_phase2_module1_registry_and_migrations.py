"""Integration tests for Phase 2 Module 1: AI tables migration, RBAC, and model registry."""

import json
from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_phase2_alembic_migration_reversible_preserving_phase1(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "phase2_mig.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"

    backend_dir = Path(__file__).resolve().parents[2]
    alembic_cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        engine = create_engine(db_url)
        command.upgrade(alembic_cfg, "20261207_0001")
        phase1_tables = set(inspect(engine).get_table_names())
        assert {"roles", "users", "farms", "farm_plots"}.issubset(phase1_tables)

        command.upgrade(alembic_cfg, "20261207_0002")
        phase2_tables = set(inspect(engine).get_table_names())
        assert {"ml_models", "crop_recommendations", "disease_detections"}.issubset(phase2_tables)

        # Downgrading Phase 2 preserves all Phase 1 tables
        command.downgrade(alembic_cfg, "20261207_0001")
        after_downgrade = set(inspect(engine).get_table_names())
        assert {"ml_models", "crop_recommendations", "disease_detections"}.isdisjoint(after_downgrade)
        assert {"roles", "users", "farms", "farm_plots"}.issubset(after_downgrade)

        command.upgrade(alembic_cfg, "head")
        engine.dispose()
        db.session.remove()


def test_model_registry_honesty_sync_and_version_activation(app, client, make_user, auth_headers, tmp_path):
    models_dir = tmp_path / "models"
    (models_dir / "crop_recommendation").mkdir(parents=True)
    (models_dir / "disease_detection").mkdir(parents=True)
    app.config["ML_MODELS_DIR"] = str(models_dir)

    make_user("admin@ai.test", role_name="admin")
    make_user("farmer@ai.test", role_name="farmer")
    admin_hdr = auth_headers("admin@ai.test")["headers"]
    farmer_hdr = auth_headers("farmer@ai.test")["headers"]

    # 1. Empty models dir -> honestly reports not_trained
    status_resp = client.get("/api/v1/ai/models/status", headers=farmer_hdr)
    assert status_resp.status_code == 200
    status_data = status_resp.get_json()["data"]
    assert status_data["crop_recommendation"]["ready"] is False
    assert status_data["crop_recommendation"]["status"] == "not_trained"
    assert status_data["disease_detection"]["ready"] is False
    assert status_data["disease_detection"]["status"] == "not_trained"

    # 2. Non-admin blocked from registry management
    assert client.get("/api/v1/ai/models", headers=farmer_hdr).status_code == 403
    assert client.post("/api/v1/ai/models/sync", headers=farmer_hdr).status_code == 403

    # 3. Invalid manifest referencing missing artifact is skipped cleanly
    bad_dir = models_dir / "crop_recommendation" / "v0.9.0"
    bad_dir.mkdir(parents=True)
    (bad_dir / "manifest.json").write_text(
        json.dumps(
            {
                "task_type": "crop_recommendation",
                "version": "v0.9.0",
                "algorithm": "RandomForestClassifier",
                "artifact_file": "missing.joblib",
            }
        ),
        encoding="utf-8",
    )

    # 4. Valid two versions v1.0.0 and v1.1.0
    for ver, acc in (("v1.0.0", 0.94), ("v1.1.0", 0.97)):
        vdir = models_dir / "crop_recommendation" / ver
        vdir.mkdir(parents=True)
        (vdir / "model.joblib").write_bytes(b"placeholder-test-binary")
        (vdir / "manifest.json").write_text(
            json.dumps(
                {
                    "task_type": "crop_recommendation",
                    "version": ver,
                    "algorithm": "RandomForestClassifier",
                    "dataset_name": "crop_recommendation.csv",
                    "artifact_file": "model.joblib",
                    "metrics": {"accuracy": acc, "f1_macro": acc},
                }
            ),
            encoding="utf-8",
        )

    sync_resp = client.post("/api/v1/ai/models/sync", headers=admin_hdr)
    assert sync_resp.status_code == 200
    sync_data = sync_resp.get_json()["data"]
    assert len(sync_data["registered"]) == 2
    assert len(sync_data["skipped"]) == 1

    models_list = client.get("/api/v1/ai/models", headers=admin_hdr).get_json()["data"]
    v10 = next(m for m in models_list if m["version"] == "v1.0.0")
    v11 = next(m for m in models_list if m["version"] == "v1.1.0")
    assert v10["is_active"] is True
    assert v11["is_active"] is False

    # Activate v1.1.0
    act_resp = client.patch(f"/api/v1/ai/models/{v11['id']}/activate", headers=admin_hdr)
    assert act_resp.status_code == 200
    assert act_resp.get_json()["data"]["is_active"] is True

    # Status now reflects crop_recommendation ready with v1.1.0
    after_status = client.get("/api/v1/ai/models/status", headers=farmer_hdr).get_json()["data"]
    assert after_status["crop_recommendation"]["ready"] is True
    assert after_status["crop_recommendation"]["active_model"]["version"] == "v1.1.0"
    assert after_status["disease_detection"]["ready"] is False

    # Deleting artifact blocks activation
    (models_dir / "crop_recommendation" / "v1.0.0" / "model.joblib").unlink()
    missing_act = client.patch(f"/api/v1/ai/models/{v10['id']}/activate", headers=admin_hdr)
    assert missing_act.status_code == 400
    assert missing_act.get_json()["code"] == "MODEL_ARTIFACT_MISSING"
