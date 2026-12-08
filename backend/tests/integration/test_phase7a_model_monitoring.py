"""Integration tests for Phase 7A PR #58: Model Health Snapshots, Rollback & Migration 0049."""

from pathlib import Path
from alembic import command
from alembic.config import Config
import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sqlalchemy import create_engine, inspect


def test_model_health_snapshots_and_version_rollback(app, client, make_user, auth_headers, tmp_path):
    make_user("ai.admin@agrimind.test", role_name="admin")
    hdr = auth_headers("ai.admin@agrimind.test")["headers"]

    X = np.array([[90, 42, 43, 24.0, 80.0, 6.5, 200.0], [20, 18, 22, 19.0, 48.0, 7.2, 60.0]], dtype=np.float64)
    y = np.array(["rice", "chickpea"])
    clf = RandomForestClassifier(n_estimators=5, random_state=7).fit(X, y)

    root = tmp_path / "models" / "crop_recommendation"
    v1_dir = root / "v1"
    v2_dir = root / "v2"
    v1_dir.mkdir(parents=True)
    v2_dir.mkdir(parents=True)

    joblib.dump({"pipeline": clf, "classes": list(clf.classes_), "version": "rf_v1", "algorithm": "RF"}, v1_dir / "crop.joblib")
    (v1_dir / "manifest.json").write_text(
        '{"task_type":"crop_recommendation","version":"rf_v1","algorithm":"RF","artifact_file":"crop.joblib"}',
        encoding="utf-8",
    )
    joblib.dump({"pipeline": clf, "classes": list(clf.classes_), "version": "rf_v2", "algorithm": "RF"}, v2_dir / "crop.joblib")
    (v2_dir / "manifest.json").write_text(
        '{"task_type":"crop_recommendation","version":"rf_v2","algorithm":"RF","artifact_file":"crop.joblib"}',
        encoding="utf-8",
    )
    app.config["ML_MODELS_DIR"] = str(tmp_path / "models")

    sync = client.post("/api/v1/ai/models/sync", headers=hdr)
    assert sync.status_code == 200
    models = client.get("/api/v1/ai/models", headers=hdr).get_json()["data"]
    v1_id = next(m["id"] for m in models if m["version"] == "rf_v1")
    v2_id = next(m["id"] for m in models if m["version"] == "rf_v2")

    # Activate v2, run a crop recommendation, capture snapshot, then rollback to standby v1
    assert client.patch(f"/api/v1/ai/models/{v2_id}/activate", headers=hdr).status_code == 200
    assert (
        client.post(
            "/api/v1/ai/crop-recommend",
            headers=hdr,
            json={"nitrogen": 90, "phosphorus": 42, "potassium": 43, "ph": 6.5, "temperature_c": 24, "humidity_pct": 80, "rainfall_mm": 200},
        ).status_code
        == 201
    )

    snap_res = client.post(f"/api/v1/ai/models/{v2_id}/health-snapshot", headers=hdr, json={})
    assert snap_res.status_code == 201
    snap = snap_res.get_json()["data"]
    assert snap["predictions_total"] >= 1
    assert snap["artifact_verified"] is True

    mon = client.get("/api/v1/ai/models/monitoring", headers=hdr)
    assert mon.status_code == 200
    assert len(mon.get_json()["data"]["snapshots"]) == 1

    rb = client.post("/api/v1/ai/models/rollback", headers=hdr, json={"task_type": "crop_recommendation"})
    assert rb.status_code == 200
    assert rb.get_json()["data"]["id"] == v1_id


def test_migration_0049_upgrade_downgrade(tmp_path, monkeypatch):
    from agrimind import create_app

    db_file = tmp_path / "mig_0049.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    with isolated_app.app_context():
        command.upgrade(cfg, "20261208_0049")
        assert "ml_model_health_snapshots" in set(inspect(create_engine(db_url)).get_table_names())

        command.downgrade(cfg, "20261208_0048")
        assert "ml_model_health_snapshots" not in set(inspect(create_engine(db_url)).get_table_names())

        command.upgrade(cfg, "20261208_0049")
        assert "ml_model_health_snapshots" in set(inspect(create_engine(db_url)).get_table_names())
