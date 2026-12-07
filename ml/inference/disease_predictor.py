"""Strict local TensorFlow + OpenCV plant disease detection inference engine."""

import json
from pathlib import Path

import numpy as np

from ml.inference.exceptions import ModelNotTrainedError
from ml.inference.image_preprocessor import (
    assess_leaf_lesion_severity,
    preprocess_leaf_for_cnn,
    validate_and_inspect_image,
)

KB_PATH = Path(__file__).resolve().parent / "treatment_knowledge_base.json"


def _load_treatment_advice(predicted_label: str) -> dict:
    kb = json.loads(KB_PATH.read_text(encoding="utf-8"))
    normalized = predicted_label.lower().replace("-", "_").replace(" ", "_")

    matched_key = "default"
    for key in kb:
        if key == "default":
            continue
        if key in normalized:
            matched_key = key
            break

    entry = kb[matched_key]
    return {
        "disease_display_name": entry.get("display_name", predicted_label),
        "symptoms": entry["symptoms"],
        "organic_treatment": entry["organic_treatment"],
        "chemical_treatment": entry["chemical_treatment"],
        "prevention": entry["prevention"],
    }


def _resolve_disease_model_bundle(models_dir: str | Path, explicit_artifact_path: str | None = None) -> tuple[Path, Path, dict]:
    base_dir = Path(models_dir) / "disease_detection"
    if explicit_artifact_path and Path(explicit_artifact_path).is_file():
        artifact_path = Path(explicit_artifact_path)
        model_dir = artifact_path.parent
        manifest_path = model_dir / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.is_file() else {}
        class_path = model_dir / manifest.get("metadata_file", "class_indices.json")
        if not class_path.is_file():
            raise ModelNotTrainedError(f"Class indices metadata missing at {class_path}.")
        return artifact_path, class_path, manifest

    manifest_path = base_dir / "manifest.json"
    if not manifest_path.is_file():
        candidates = sorted(base_dir.rglob("manifest.json")) if base_dir.exists() else []
        if not candidates:
            raise ModelNotTrainedError(
                "No trained crop disease detection model is available. Train a local CNN with ml/training/train_disease_model.py."
            )
        manifest_path = candidates[-1]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    artifact_file = manifest.get("artifact_file")
    if not artifact_file:
        raise ModelNotTrainedError("Disease detection manifest.json does not specify an artifact_file.")

    artifact_path = (manifest_path.parent / artifact_file).resolve()
    if not artifact_path.is_file():
        raise ModelNotTrainedError(f"Trained disease model artifact not found at {artifact_path}.")

    class_path = (manifest_path.parent / manifest.get("metadata_file", "class_indices.json")).resolve()
    if not class_path.is_file():
        raise ModelNotTrainedError(f"Class indices file not found at {class_path}.")
    return artifact_path, class_path, manifest


def detect_leaf_disease(
    models_dir: str | Path,
    image_path: str | Path,
    explicit_artifact_path: str | None = None,
    top_k: int = 3,
) -> dict:
    """Validate leaf image with OpenCV, run local TensorFlow CNN, assess severity, and lookup advice."""
    artifact_path, class_path, manifest = _resolve_disease_model_bundle(
        models_dir, explicit_artifact_path=explicit_artifact_path
    )

    bgr, quality = validate_and_inspect_image(image_path)
    class_meta = json.loads(class_path.read_text(encoding="utf-8"))
    classes = class_meta["classes"] if isinstance(class_meta, dict) and "classes" in class_meta else list(class_meta)
    img_size = tuple(class_meta.get("image_size", [128, 128])) if isinstance(class_meta, dict) else (128, 128)

    import tensorflow as tf

    model = tf.keras.models.load_model(artifact_path)
    tensor = preprocess_leaf_for_cnn(bgr, target_size=img_size)
    probs = model.predict(tensor, verbose=0)[0]

    ranked_indices = np.argsort(probs)[::-1][: min(top_k, len(classes))]
    top_predictions = [
        {"disease": str(classes[idx]), "confidence": round(float(probs[idx]), 4)}
        for idx in ranked_indices
    ]

    top = top_predictions[0]
    predicted_label = top["disease"]
    crop_name = predicted_label.split("___")[0].replace("_", " ") if "___" in predicted_label else None

    severity = assess_leaf_lesion_severity(bgr, predicted_label)
    treatment = _load_treatment_advice(predicted_label)

    return {
        "crop_name": crop_name,
        "predicted_disease": predicted_label,
        "confidence_score": top["confidence"],
        "top_predictions": top_predictions,
        "image_quality": quality,
        "severity_level": severity["severity_level"],
        "affected_area_pct": severity["affected_area_pct"],
        "treatment_advice": treatment,
        "model_version": str(manifest.get("version") or "unknown"),
        "algorithm": str(manifest.get("algorithm") or "TensorFlowCNN"),
    }
