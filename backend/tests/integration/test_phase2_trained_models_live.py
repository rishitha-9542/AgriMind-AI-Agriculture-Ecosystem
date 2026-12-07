"""Live verification tests using the real locally trained crop and PlantVillage models when present."""

from pathlib import Path

import pytest


PROJECT_ROOT = Path(__file__).resolve().parents[3]
REAL_MODELS_DIR = PROJECT_ROOT / "ml" / "models"
REAL_PLANT_DIR = PROJECT_ROOT / "ml" / "datasets" / "raw" / "plant_disease"

CROP_MODEL_READY = (REAL_MODELS_DIR / "crop_recommendation" / "v1.0.0" / "model.joblib").is_file()
DISEASE_MODEL_READY = (REAL_MODELS_DIR / "disease_detection" / "v1.0.0" / "model.keras").is_file()


@pytest.mark.skipif(
    not (CROP_MODEL_READY and DISEASE_MODEL_READY),
    reason="Real local trained model artifacts not present on this machine.",
)
def test_real_trained_models_sync_crop_and_disease_apis(app, client, make_user, auth_headers):
    app.config["ML_MODELS_DIR"] = str(REAL_MODELS_DIR)

    make_user("admin@realml.test", role_name="admin")
    make_user("farmer@realml.test", role_name="farmer")
    admin_hdr = auth_headers("admin@realml.test")["headers"]
    farmer_hdr = auth_headers("farmer@realml.test")["headers"]

    # Register trained models in the model registry
    sync_resp = client.post("/api/v1/ai/models/sync", headers=admin_hdr)
    assert sync_resp.status_code == 200
    registered = sync_resp.get_json()["data"]["registered"]
    assert len(registered) >= 2

    status_resp = client.get("/api/v1/ai/models/status", headers=farmer_hdr)
    assert status_resp.status_code == 200
    status_data = status_resp.get_json()["data"]
    assert status_data["crop_recommendation"]["ready"] is True
    assert status_data["disease_detection"]["ready"] is True

    # Real Crop Recommendation prediction (Rice-like soil & high rainfall)
    crop_resp = client.post(
        "/api/v1/ai/crop-recommend",
        headers=farmer_hdr,
        json={
            "nitrogen": 90,
            "phosphorus": 42,
            "potassium": 43,
            "ph": 6.5,
            "temperature_c": 21.0,
            "humidity_pct": 82.0,
            "rainfall_mm": 210.0,
        },
    )
    assert crop_resp.status_code == 201
    crop_data = crop_resp.get_json()["data"]
    assert crop_data["recommended_crop"] == "rice"
    assert crop_data["confidence_score"] > 0.5
    assert crop_data["model_version"] == "v1.0.0"

    # Real PlantVillage Disease Detection prediction if raw sample image exists
    sample_candidates = list((REAL_PLANT_DIR / "Tomato___Early_blight").glob("*.JPG")) + list(
        (REAL_PLANT_DIR / "Tomato___Early_blight").glob("*.jpg")
    )
    if sample_candidates:
        sample_path = sample_candidates[0]
        with sample_path.open("rb") as img_fh:
            det_resp = client.post(
                "/api/v1/ai/disease-detect",
                headers=farmer_hdr,
                data={"image": (img_fh, sample_path.name)},
                content_type="multipart/form-data",
            )
        assert det_resp.status_code == 201
        det_data = det_resp.get_json()["data"]
        assert det_data["confidence_score"] > 0.0
        assert det_data["severity_level"] in ("healthy", "mild", "moderate", "severe")
        assert det_data["model_version"] == "v1.0.0"
