"""Integration tests for Phase 7A PR #56: Explainable Crop Recommendations."""

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier


def test_explainable_crop_recommendation_and_endpoint(app, client, make_user, auth_headers, tmp_path):
    make_user("explain@farm.test", role_name="farmer")
    hdr = auth_headers("explain@farm.test")["headers"]

    # Seed tiny deterministic sklearn classifier artifact for live explainability test
    X = np.array(
        [
            [90, 42, 43, 24.0, 80.0, 6.5, 200.0],
            [85, 45, 40, 23.0, 82.0, 6.4, 210.0],
            [20, 18, 22, 19.0, 48.0, 7.2, 60.0],
            [22, 15, 20, 18.0, 45.0, 7.1, 55.0],
        ],
        dtype=np.float64,
    )
    y = np.array(["rice", "rice", "chickpea", "chickpea"])
    clf = RandomForestClassifier(n_estimators=10, random_state=42).fit(X, y)

    model_dir = tmp_path / "models" / "crop_recommendation"
    model_dir.mkdir(parents=True, exist_ok=True)
    artifact = model_dir / "crop_model.joblib"
    joblib.dump({"pipeline": clf, "classes": list(clf.classes_), "version": "rf_7a_test", "algorithm": "RandomForestClassifier"}, artifact)
    (model_dir / "manifest.json").write_text(
        '{"task_type":"crop_recommendation","version":"rf_7a_test","algorithm":"RandomForestClassifier","artifact_file":"crop_model.joblib"}',
        encoding="utf-8",
    )
    app.config["ML_MODELS_DIR"] = str(tmp_path / "models")

    # Request recommendation with slightly low N (30 kg/ha) to verify limiting factor explanation
    res = client.post(
        "/api/v1/ai/crop-recommend",
        headers=hdr,
        json={
            "nitrogen": 30,
            "phosphorus": 42,
            "potassium": 43,
            "ph": 6.5,
            "temperature_c": 24.0,
            "humidity_pct": 80.0,
            "rainfall_mm": 200.0,
        },
    )
    assert res.status_code == 201
    data = res.get_json()["data"]
    assert "explanation" in data
    exp = data["explanation"]
    assert len(exp["feature_contributions"]) == 7
    assert sum(c["model_importance_pct"] for c in exp["feature_contributions"]) >= 99.0
    n_row = next(c for c in exp["feature_contributions"] if c["feature"] == "nitrogen")
    assert n_row["impact_direction"] == "limiting"
    assert "+10.0 kg/ha" in n_row["guidance"]

    # Historical explain endpoint works and enforces user ownership
    rec_id = data["id"]
    exp_res = client.get(f"/api/v1/ai/crop-recommendations/{rec_id}/explain", headers=hdr)
    assert exp_res.status_code == 200
    assert exp_res.get_json()["data"]["explanation"]["limiting_factors_count"] >= 1

    make_user("other@farm.test", role_name="farmer")
    other_hdr = auth_headers("other@farm.test")["headers"]
    assert client.get(f"/api/v1/ai/crop-recommendations/{rec_id}/explain", headers=other_hdr).status_code == 403
