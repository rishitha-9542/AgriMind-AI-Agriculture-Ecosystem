"""Unit tests for local ML training, OpenCV preprocessing, and strict inference."""

import csv
import cv2
import numpy as np
import pytest

from ml.inference.crop_predictor import predict_crop_suitability
from ml.inference.disease_predictor import detect_leaf_disease
from ml.inference.exceptions import InvalidImageError, ModelNotTrainedError
from ml.inference.image_preprocessor import assess_leaf_lesion_severity, validate_and_inspect_image
from ml.training.evaluate_models import collect_local_model_evaluations
from ml.training.train_crop_model import train_crop_recommendation_model
from ml.training.train_disease_model import train_disease_detection_model


def test_predictors_raise_strict_error_when_models_missing(tmp_path):
    with pytest.raises(ModelNotTrainedError):
        predict_crop_suitability(tmp_path, 90, 42, 43, 6.5, 22.0, 80.0, 200.0)

    dummy_img = tmp_path / "leaf.png"
    cv2.imwrite(str(dummy_img), np.full((128, 128, 3), (40, 160, 40), dtype=np.uint8))
    with pytest.raises(ModelNotTrainedError):
        detect_leaf_disease(tmp_path, dummy_img)


def test_crop_training_evaluation_and_inference(tmp_path):
    csv_path = tmp_path / "crop_data.csv"
    rows = []
    # Distinct clusters for 3 crops
    for i in range(15):
        rows.append([85 + i % 10, 45 + i % 5, 40 + i % 5, 23 + (i % 3), 82 + (i % 5), 6.4, 220 + i * 2, "rice"])
        rows.append([35 + i % 10, 60 + i % 5, 25 + i % 5, 16 + (i % 3), 55 + (i % 5), 6.8, 70 + i * 2, "wheat"])
        rows.append([110 + i % 10, 35 + i % 5, 55 + i % 5, 29 + (i % 3), 65 + (i % 5), 6.1, 110 + i * 2, "maize"])

    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["N", "P", "K", "temperature", "humidity", "ph", "rainfall", "label"])
        writer.writerows(rows)

    models_root = tmp_path / "models"
    manifest = train_crop_recommendation_model(csv_path, models_root, version="v1.0.0")
    assert manifest["metrics"]["accuracy"] >= 0.85
    assert (models_root / "crop_recommendation" / "v1.0.0" / "model.joblib").is_file()

    result = predict_crop_suitability(models_root, 90, 46, 42, 6.4, 24.0, 83.0, 230.0)
    assert result["recommended_crop"] == "rice"
    assert 0.0 <= result["confidence_score"] <= 1.0
    assert len(result["top_candidates"]) == 3
    assert result["soil_analysis"]["parameters"]["ph"]["status"] == "optimal"

    evals = collect_local_model_evaluations(models_root)
    assert len(evals["crop_recommendation"]) == 1
    assert evals["crop_recommendation"][0]["artifact_exists"] is True


def test_opencv_validation_and_lesion_severity(tmp_path):
    tiny_img = tmp_path / "tiny.png"
    cv2.imwrite(str(tiny_img), np.zeros((32, 32, 3), dtype=np.uint8))
    with pytest.raises(InvalidImageError):
        validate_and_inspect_image(tiny_img)

    # Healthy green leaf
    healthy_bgr = np.full((128, 128, 3), (40, 170, 45), dtype=np.uint8)
    healthy_sev = assess_leaf_lesion_severity(healthy_bgr, "Tomato___healthy")
    assert healthy_sev["severity_level"] == "healthy"

    # Diseased leaf with ~30% brown/yellow necrotic patch (BGR: low blue, moderate green, higher red)
    diseased_bgr = np.full((128, 128, 3), (40, 170, 45), dtype=np.uint8)
    diseased_bgr[20:90, 20:90] = (20, 95, 165)
    diseased_sev = assess_leaf_lesion_severity(diseased_bgr, "Tomato___Early_blight")
    assert diseased_sev["affected_area_pct"] > 12.0
    assert diseased_sev["severity_level"] in ("moderate", "severe")


def test_disease_cnn_training_and_inference(tmp_path):
    data_dir = tmp_path / "plant_disease"
    healthy_dir = data_dir / "Tomato___healthy"
    blight_dir = data_dir / "Tomato___Early_blight"
    healthy_dir.mkdir(parents=True)
    blight_dir.mkdir(parents=True)

    rng = np.random.default_rng(42)
    for i in range(6):
        h_img = np.full((64, 64, 3), (35, 165, 40), dtype=np.uint8)
        h_img = np.clip(h_img + rng.integers(-10, 10, size=h_img.shape), 0, 255).astype(np.uint8)
        cv2.imwrite(str(healthy_dir / f"h_{i}.png"), h_img)

        b_img = np.full((64, 64, 3), (35, 165, 40), dtype=np.uint8)
        b_img[10:50, 10:50] = (20, 90, 160)
        b_img = np.clip(b_img + rng.integers(-10, 10, size=b_img.shape), 0, 255).astype(np.uint8)
        cv2.imwrite(str(blight_dir / f"b_{i}.png"), b_img)

    models_root = tmp_path / "models"
    manifest = train_disease_detection_model(
        data_dir,
        models_root,
        version="v1.0.0",
        epochs=2,
        batch_size=4,
        img_size=64,
    )
    assert (models_root / "disease_detection" / "v1.0.0" / "model.keras").is_file()
    assert manifest["metrics"]["num_classes"] == 2

    test_leaf = tmp_path / "sample_blight.png"
    sample = np.full((128, 128, 3), (35, 165, 40), dtype=np.uint8)
    sample[20:100, 20:100] = (20, 90, 160)
    cv2.imwrite(str(test_leaf), sample)

    pred = detect_leaf_disease(models_root, test_leaf)
    assert pred["predicted_disease"] in ("Tomato___healthy", "Tomato___Early_blight")
    assert 0.0 <= pred["confidence_score"] <= 1.0
    assert pred["severity_level"] in ("healthy", "mild", "moderate", "severe")
    assert "symptoms" in pred["treatment_advice"]
