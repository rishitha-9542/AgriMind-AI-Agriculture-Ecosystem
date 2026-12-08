"""Integration tests for Phase 7A PR #63: PSI Model Feature & Confidence Drift Evaluation."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

from agrimind.extensions import db
from agrimind.models.ai_records import MLModel


def test_model_drift_evaluation_and_rbac(client, make_user, auth_headers, tmp_path):
    make_user("drift.admin@agrimind.test", role_name="admin")
    make_user("drift.farmer@agrimind.test", role_name="farmer")
    hdr = auth_headers("drift.admin@agrimind.test")["headers"]
    farmer_hdr = auth_headers("drift.farmer@agrimind.test")["headers"]

    # Create a real registered crop recommendation model pointing at valid bundle artifact
    art = tmp_path / "crop_drift_v1.joblib"
    import joblib
    import numpy as np
    from sklearn.ensemble import RandomForestClassifier

    X = np.array([[90, 42, 43, 24.0, 80.0, 6.5, 200.0], [20, 18, 22, 19.0, 48.0, 7.2, 60.0]], dtype=np.float64)
    y = np.array(["rice", "chickpea"])
    clf = RandomForestClassifier(n_estimators=5, random_state=7).fit(X, y)
    joblib.dump(
        {"pipeline": clf, "classes": list(clf.classes_), "version": "rf_drift_v1", "algorithm": "RandomForest"},
        art,
    )

    with client.application.app_context():
        m = MLModel(
            task_type="crop_recommendation",
            version="rf_drift_v1",
            algorithm="RandomForest",
            artifact_path=str(art),
            metrics_json={"accuracy": 0.94},
            is_active=True,
        )
        db.session.add(m)
        db.session.commit()
        model_id = m.id

    # Seed skewed crop inference traffic so PSI > 0
    for _ in range(4):
        assert (
            client.post(
                "/api/v1/ai/crop-recommend",
                headers=farmer_hdr,
                json={
                    "nitrogen": 135,
                    "phosphorus": 130,
                    "potassium": 140,
                    "ph": 8.2,
                    "temperature_c": 38.0,
                    "humidity_pct": 92.0,
                    "rainfall_mm": 300.0,
                },
            ).status_code
            == 201
        )

    assert client.post(f"/api/v1/ai/models/{model_id}/drift-check", headers=farmer_hdr).status_code == 403

    res = client.post(f"/api/v1/ai/models/{model_id}/drift-check", headers=hdr)
    assert res.status_code == 201
    report = res.get_json()["data"]
    assert report["sample_size"] >= 4
    assert report["overall_psi"] > 0.2
    assert report["drift_status"] in {"moderate_shift", "significant_drift"}

    listed = client.get("/api/v1/ai/models/drift-reports", headers=hdr)
    assert listed.status_code == 200
    assert len(listed.get_json()["data"]["items"]) >= 1


def test_migration_0053_upgrade_downgrade(tmp_path, monkeypatch):
    from agrimind import create_app

    db_file = tmp_path / "mig_0053.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    with isolated_app.app_context():
        command.upgrade(cfg, "20261208_0053")
        assert "model_drift_reports" in set(inspect(create_engine(db_url)).get_table_names())

        command.downgrade(cfg, "20261208_0052")
        assert "model_drift_reports" not in set(inspect(create_engine(db_url)).get_table_names())

        command.upgrade(cfg, "20261208_0053")
        assert "model_drift_reports" in set(inspect(create_engine(db_url)).get_table_names())
