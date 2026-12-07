"""Integration tests for Phase 2 Module 3: AI Crop Recommendation and Disease Detection APIs."""

import csv
import io
import cv2
import numpy as np

from ml.training.train_crop_model import train_crop_recommendation_model
from ml.training.train_disease_model import train_disease_detection_model


def test_ai_prediction_endpoints_return_503_when_untrained(app, client, make_user, auth_headers, tmp_path):
    models_dir = tmp_path / "empty_models"
    (models_dir / "crop_recommendation").mkdir(parents=True)
    (models_dir / "disease_detection").mkdir(parents=True)
    app.config["ML_MODELS_DIR"] = str(models_dir)

    make_user("farmer@untrained.test", role_name="farmer")
    hdr = auth_headers("farmer@untrained.test")["headers"]

    crop_resp = client.post(
        "/api/v1/ai/crop-recommend",
        headers=hdr,
        json={
            "nitrogen": 90,
            "phosphorus": 42,
            "potassium": 43,
            "ph": 6.5,
            "temperature_c": 24,
            "humidity_pct": 80,
            "rainfall_mm": 210,
        },
    )
    assert crop_resp.status_code == 503
    assert crop_resp.get_json()["code"] == "MODEL_NOT_TRAINED"

    png_buf = io.BytesIO()
    ok, encoded = cv2.imencode(".png", np.full((128, 128, 3), (40, 170, 40), dtype=np.uint8))
    assert ok
    png_buf.write(encoded.tobytes())
    png_buf.seek(0)

    disease_resp = client.post(
        "/api/v1/ai/disease-detect",
        headers=hdr,
        data={"image": (png_buf, "leaf.png")},
        content_type="multipart/form-data",
    )
    assert disease_resp.status_code == 503
    assert disease_resp.get_json()["code"] == "MODEL_NOT_TRAINED"


def test_end_to_end_crop_recommend_and_disease_detect_apis(app, client, make_user, auth_headers, tmp_path):
    models_dir = tmp_path / "models"
    app.config["ML_MODELS_DIR"] = str(models_dir)

    # Train real local crop model
    csv_path = tmp_path / "crops.csv"
    rows = []
    for i in range(15):
        rows.append([85 + i % 10, 45 + i % 5, 40 + i % 5, 23 + (i % 3), 82 + (i % 5), 6.4, 220 + i * 2, "rice"])
        rows.append([35 + i % 10, 60 + i % 5, 25 + i % 5, 16 + (i % 3), 55 + (i % 5), 6.8, 70 + i * 2, "wheat"])
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["N", "P", "K", "temperature", "humidity", "ph", "rainfall", "label"])
        w.writerows(rows)
    train_crop_recommendation_model(csv_path, models_dir, version="v1.0.0")

    # Train real local disease CNN
    data_dir = tmp_path / "leaf_ds"
    (data_dir / "Tomato___healthy").mkdir(parents=True)
    (data_dir / "Tomato___Early_blight").mkdir(parents=True)
    rng = np.random.default_rng(7)
    for i in range(6):
        h = np.clip(np.full((64, 64, 3), (35, 165, 40), dtype=np.int16) + rng.integers(-8, 8, (64, 64, 3)), 0, 255)
        cv2.imwrite(str(data_dir / "Tomato___healthy" / f"h_{i}.png"), h.astype(np.uint8))
        b = np.full((64, 64, 3), (35, 165, 40), dtype=np.uint8)
        b[12:52, 12:52] = (20, 90, 160)
        cv2.imwrite(str(data_dir / "Tomato___Early_blight" / f"b_{i}.png"), b)
    train_disease_detection_model(data_dir, models_dir, version="v1.0.0", epochs=2, batch_size=4, img_size=64)

    make_user("admin@api.test", role_name="admin")
    make_user("farmer1@api.test", role_name="farmer")
    make_user("farmer2@api.test", role_name="farmer")
    admin_hdr = auth_headers("admin@api.test")["headers"]
    f1_hdr = auth_headers("farmer1@api.test")["headers"]
    f2_hdr = auth_headers("farmer2@api.test")["headers"]

    # Sync local models
    sync_resp = client.post("/api/v1/ai/models/sync", headers=admin_hdr)
    assert sync_resp.status_code == 200
    assert len(sync_resp.get_json()["data"]["registered"]) == 2

    # Farmer 1 creates farm & plot
    farm_id = client.post(
        "/api/v1/farms",
        headers=f1_hdr,
        json={"name": "AI Farm", "district": "Pune", "state": "Maharashtra", "total_area_acres": 5.0},
    ).get_json()["data"]["id"]
    plot_id = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=f1_hdr,
        json={"name": "Plot 1", "area_acres": 2.0, "soil_type": "Loamy", "irrigation_type": "Drip"},
    ).get_json()["data"]["id"]

    # Farmer 2 cannot link prediction to Farmer 1's farm
    forbidden_rec = client.post(
        "/api/v1/ai/crop-recommend",
        headers=f2_hdr,
        json={
            "nitrogen": 90,
            "phosphorus": 46,
            "potassium": 42,
            "ph": 6.4,
            "temperature_c": 24,
            "humidity_pct": 83,
            "rainfall_mm": 230,
            "farm_id": farm_id,
        },
    )
    assert forbidden_rec.status_code == 403

    # Farmer 1 gets real crop recommendation
    rec_resp = client.post(
        "/api/v1/ai/crop-recommend",
        headers=f1_hdr,
        json={
            "nitrogen": 90,
            "phosphorus": 46,
            "potassium": 42,
            "ph": 6.4,
            "temperature_c": 24,
            "humidity_pct": 83,
            "rainfall_mm": 230,
            "plot_id": plot_id,
        },
    )
    assert rec_resp.status_code == 201
    rec_data = rec_resp.get_json()["data"]
    assert rec_data["recommended_crop"] == "rice"
    assert rec_data["farm_id"] == farm_id
    assert rec_data["model_version"] == "v1.0.0"

    # History endpoint shows Farmer 1's prediction, not Farmer 2's
    assert len(client.get("/api/v1/ai/crop-recommendations", headers=f1_hdr).get_json()["data"]["items"]) == 1
    assert len(client.get("/api/v1/ai/crop-recommendations", headers=f2_hdr).get_json()["data"]["items"]) == 0

    # Farmer 1 uploads leaf image for disease detection
    sample_leaf = np.full((128, 128, 3), (35, 165, 40), dtype=np.uint8)
    sample_leaf[20:100, 20:100] = (20, 90, 160)
    _, encoded = cv2.imencode(".png", sample_leaf)
    det_resp = client.post(
        "/api/v1/ai/disease-detect",
        headers=f1_hdr,
        data={"image": (io.BytesIO(encoded.tobytes()), "tomato_leaf.png"), "plot_id": str(plot_id)},
        content_type="multipart/form-data",
    )
    assert det_resp.status_code == 201
    det_data = det_resp.get_json()["data"]
    assert det_data["predicted_disease"] in ("Tomato___healthy", "Tomato___Early_blight")
    assert det_data["severity_level"] in ("healthy", "mild", "moderate", "severe")
    assert "symptoms" in det_data["treatment_advice"]

    # Fetch stored leaf image & history
    img_fetch = client.get(det_data["image_url"])
    assert img_fetch.status_code == 200
    assert len(client.get("/api/v1/ai/disease-detections", headers=f1_hdr).get_json()["data"]["items"]) == 1

    # Tiny invalid leaf image (<64x64) rejected with 400
    _, tiny_enc = cv2.imencode(".png", np.zeros((32, 32, 3), dtype=np.uint8))
    tiny_resp = client.post(
        "/api/v1/ai/disease-detect",
        headers=f1_hdr,
        data={"image": (io.BytesIO(tiny_enc.tobytes()), "tiny.png")},
        content_type="multipart/form-data",
    )
    assert tiny_resp.status_code == 400
    assert tiny_resp.get_json()["code"] == "INVALID_LEAF_IMAGE"
