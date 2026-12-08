"""Integration tests for Phase 7A PR #57: Disease Confidence Calibration & Uncertainty Reporting."""

import io
import json

import numpy as np
from PIL import Image


def test_disease_confidence_calibration_helper_and_api(app, client, make_user, auth_headers, tmp_path):
    from ml.inference.disease_predictor import compute_confidence_calibration

    low_cal = compute_confidence_calibration(
        [0.51, 0.44, 0.05],
        [{"disease": "Tomato___Early_blight", "confidence": 0.51}, {"disease": "Tomato___Late_blight", "confidence": 0.44}],
        image_quality={"is_blurry": True},
    )
    assert low_cal["confidence_tier"] == "low_review_recommended"
    assert low_cal["review_recommended"] is True
    assert low_cal["differential_diagnosis"]["disease"] == "Tomato___Late_blight"
    assert len(low_cal["review_reasons"]) == 3

    import tensorflow as tf

    classes = ["Tomato___healthy", "Tomato___Early_blight"]
    model = tf.keras.Sequential(
        [
            tf.keras.layers.Input(shape=(32, 32, 3)),
            tf.keras.layers.Flatten(),
            tf.keras.layers.Dense(2, activation="softmax"),
        ]
    )
    model_dir = tmp_path / "models" / "disease_detection"
    model_dir.mkdir(parents=True, exist_ok=True)
    model_path = model_dir / "cnn.keras"
    model.save(model_path)
    (model_dir / "class_indices.json").write_text(
        json.dumps({"classes": classes, "image_size": [32, 32]}), encoding="utf-8"
    )
    (model_dir / "manifest.json").write_text(
        json.dumps(
            {
                "task_type": "disease_detection",
                "version": "cnn_7a_test",
                "algorithm": "TinyCNN",
                "artifact_file": "cnn.keras",
                "metadata_file": "class_indices.json",
            }
        ),
        encoding="utf-8",
    )
    app.config["ML_MODELS_DIR"] = str(tmp_path / "models")

    make_user("scanner@farm.test", role_name="farmer")
    hdr = auth_headers("scanner@farm.test")["headers"]

    img_buf = io.BytesIO()
    Image.fromarray(np.full((64, 64, 3), 120, dtype=np.uint8)).save(img_buf, format="PNG")
    img_buf.seek(0)

    res = client.post(
        "/api/v1/ai/disease-detect",
        headers=hdr,
        content_type="multipart/form-data",
        data={"image": (img_buf, "leaf.png")},
    )
    assert res.status_code == 201
    det = res.get_json()["data"]
    assert "confidence_report" in det
    assert "normalized_entropy" in det["confidence_report"]
    assert "runner_up_margin" in det["confidence_report"]

    rep = client.get(f"/api/v1/ai/disease-detections/{det['id']}/confidence-report", headers=hdr)
    assert rep.status_code == 200
    assert rep.get_json()["data"]["detection_id"] == det["id"]

    make_user("other2@farm.test", role_name="farmer")
    other_hdr = auth_headers("other2@farm.test")["headers"]
    assert client.get(f"/api/v1/ai/disease-detections/{det['id']}/confidence-report", headers=other_hdr).status_code == 403
