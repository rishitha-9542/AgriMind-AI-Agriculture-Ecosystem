"""Strict local Scikit-learn crop recommendation inference engine."""

import json
from pathlib import Path

import joblib
import numpy as np

from ml.inference.agronomy_analyzer import analyze_soil_and_environment
from ml.inference.exceptions import ModelNotTrainedError

FEATURE_ORDER = ["nitrogen", "phosphorus", "potassium", "temperature_c", "humidity_pct", "ph", "rainfall_mm"]


def _resolve_model_bundle(models_dir: str | Path, explicit_artifact_path: str | None = None) -> tuple[Path, dict]:
    base_dir = Path(models_dir) / "crop_recommendation"
    if explicit_artifact_path and Path(explicit_artifact_path).is_file():
        artifact_path = Path(explicit_artifact_path)
        manifest_path = artifact_path.parent / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.is_file() else {}
        return artifact_path, manifest

    manifest_path = base_dir / "manifest.json"
    if not manifest_path.is_file():
        candidates = sorted(base_dir.rglob("manifest.json")) if base_dir.exists() else []
        if not candidates:
            raise ModelNotTrainedError(
                "No trained crop recommendation model is available. Train a local model with ml/training/train_crop_model.py."
            )
        manifest_path = candidates[-1]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    artifact_file = manifest.get("artifact_file")
    if not artifact_file:
        raise ModelNotTrainedError("Crop recommendation manifest.json does not specify an artifact_file.")

    artifact_path = (manifest_path.parent / artifact_file).resolve()
    if not artifact_path.is_file():
        raise ModelNotTrainedError(f"Trained crop model artifact not found at {artifact_path}.")
    return artifact_path, manifest


def predict_crop_suitability(
    models_dir: str | Path,
    nitrogen: float,
    phosphorus: float,
    potassium: float,
    ph: float,
    temperature_c: float,
    humidity_pct: float,
    rainfall_mm: float,
    explicit_artifact_path: str | None = None,
    top_k: int = 3,
) -> dict:
    """Load trained Scikit-learn pipeline and return top-K crop predictions + parameter analysis."""
    artifact_path, manifest = _resolve_model_bundle(models_dir, explicit_artifact_path=explicit_artifact_path)
    bundle = joblib.load(artifact_path)
    pipeline = bundle["pipeline"]
    classes = list(bundle.get("classes") or pipeline.classes_)

    features = np.array(
        [[nitrogen, phosphorus, potassium, temperature_c, humidity_pct, ph, rainfall_mm]],
        dtype=np.float64,
    )

    if hasattr(pipeline, "predict_proba"):
        probs = pipeline.predict_proba(features)[0]
        ranked_indices = np.argsort(probs)[::-1][:top_k]
        candidates = [
            {"crop": str(classes[idx]), "confidence": round(float(probs[idx]), 4)}
            for idx in ranked_indices
        ]
    else:
        pred = str(pipeline.predict(features)[0])
        candidates = [{"crop": pred, "confidence": 1.0}]

    top_prediction = candidates[0]
    soil_analysis = analyze_soil_and_environment(
        nitrogen=nitrogen,
        phosphorus=phosphorus,
        potassium=potassium,
        ph=ph,
        temperature_c=temperature_c,
        humidity_pct=humidity_pct,
        rainfall_mm=rainfall_mm,
    )

    return {
        "recommended_crop": top_prediction["crop"],
        "confidence_score": top_prediction["confidence"],
        "top_candidates": candidates,
        "soil_analysis": soil_analysis,
        "model_version": str(bundle.get("version") or manifest.get("version") or "unknown"),
        "algorithm": str(bundle.get("algorithm") or manifest.get("algorithm") or type(pipeline).__name__),
    }
