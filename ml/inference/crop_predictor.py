"""Strict local Scikit-learn crop recommendation inference engine."""

import json
from pathlib import Path

import joblib
import numpy as np

from ml.inference.agronomy_analyzer import analyze_soil_and_environment
from ml.inference.exceptions import ModelNotTrainedError

FEATURE_ORDER = ["nitrogen", "phosphorus", "potassium", "temperature_c", "humidity_pct", "ph", "rainfall_mm"]

OPTIMAL_CENTROIDS = {
    "nitrogen": (40.0, 120.0),
    "phosphorus": (25.0, 80.0),
    "potassium": (25.0, 120.0),
    "ph": (5.5, 7.8),
    "temperature_c": (15.0, 35.0),
    "humidity_pct": (35.0, 85.0),
    "rainfall_mm": (50.0, 250.0),
}


def _extract_feature_importances(pipeline) -> dict[str, float]:
    """Extract normalized feature importance weights from sklearn pipeline/estimator."""
    raw = None
    estimator = pipeline
    if hasattr(pipeline, "named_steps"):
        for step in reversed(list(pipeline.named_steps.values())):
            if hasattr(step, "feature_importances_") or hasattr(step, "coef_"):
                estimator = step
                break
    if hasattr(estimator, "feature_importances_"):
        raw = np.asarray(estimator.feature_importances_, dtype=np.float64)
    elif hasattr(estimator, "coef_"):
        coef = np.asarray(estimator.coef_, dtype=np.float64)
        raw = np.mean(np.abs(coef), axis=0) if coef.ndim > 1 else np.abs(coef)

    if raw is None or len(raw) != len(FEATURE_ORDER) or float(np.sum(raw)) <= 0.0:
        equal = round(100.0 / len(FEATURE_ORDER), 2)
        return {name: equal for name in FEATURE_ORDER}

    total = float(np.sum(raw))
    return {name: round(float(raw[i] / total) * 100.0, 2) for i, name in enumerate(FEATURE_ORDER)}


def explain_crop_inputs(
    *,
    feature_values: dict[str, float],
    soil_analysis: dict,
    candidates: list[dict],
    importance_pct_map: dict[str, float] | None = None,
) -> dict:
    """Build transparent per-feature contribution and counterfactual guidance for a crop prediction."""
    weights = importance_pct_map or {name: round(100.0 / len(FEATURE_ORDER), 2) for name in FEATURE_ORDER}
    params = soil_analysis.get("parameters", {})
    contributions = []

    for feat in FEATURE_ORDER:
        val = float(feature_values.get(feat, 0.0))
        low, high = OPTIMAL_CENTROIDS[feat]
        span = max(1.0, high - low)
        midpoint = (low + high) / 2.0

        if low <= val <= high:
            dist = abs(val - midpoint) / (span / 2.0)
            alignment = round(max(65.0, 100.0 - dist * 30.0), 1)
            direction = "positive"
            remedy = "Within target agronomic window."
        elif val < low:
            deficit = round(low - val, 2)
            alignment = round(max(10.0, 60.0 - (deficit / span) * 50.0), 1)
            direction = "limiting"
            remedy = f"Increase by +{deficit} {params.get(feat, {}).get('unit', '')} to enter optimal range.".strip()
        else:
            excess = round(val - high, 2)
            alignment = round(max(15.0, 62.0 - (excess / span) * 45.0), 1)
            direction = "excess"
            remedy = f"Reduce/buffer excess (-{excess} {params.get(feat, {}).get('unit', '')}) where manageable.".strip()

        contributions.append(
            {
                "feature": feat,
                "input_value": val,
                "unit": params.get(feat, {}).get("unit", ""),
                "model_importance_pct": weights.get(feat, 14.3),
                "alignment_score_pct": alignment,
                "impact_direction": direction,
                "guidance": remedy,
            }
        )

    contributions.sort(key=lambda item: (-item["model_importance_pct"], -item["alignment_score_pct"]))
    top_drivers = [c["feature"] for c in contributions if c["impact_direction"] == "positive"][:3]
    limiting = [c for c in contributions if c["impact_direction"] != "positive"]
    top_conf = float(candidates[0]["confidence"]) if candidates else 1.0
    second_conf = float(candidates[1]["confidence"]) if len(candidates) > 1 else 0.0

    return {
        "feature_contributions": contributions,
        "top_drivers": top_drivers,
        "limiting_factors_count": len(limiting),
        "limiting_factors": limiting,
        "confidence_margin": round(top_conf - second_conf, 4),
        "summary": (
            f"Decision led by {', '.join(top_drivers) if top_drivers else 'combined soil profile'} "
            f"with {len(limiting)} limiting parameter(s) and {round((top_conf - second_conf) * 100, 1)}% margin over runner-up."
        ),
    }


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
    importances = _extract_feature_importances(pipeline)
    explanation = explain_crop_inputs(
        feature_values={
            "nitrogen": nitrogen,
            "phosphorus": phosphorus,
            "potassium": potassium,
            "temperature_c": temperature_c,
            "humidity_pct": humidity_pct,
            "ph": ph,
            "rainfall_mm": rainfall_mm,
        },
        soil_analysis=soil_analysis,
        candidates=candidates,
        importance_pct_map=importances,
    )

    return {
        "recommended_crop": top_prediction["crop"],
        "confidence_score": top_prediction["confidence"],
        "top_candidates": candidates,
        "soil_analysis": soil_analysis,
        "explanation": explanation,
        "model_version": str(bundle.get("version") or manifest.get("version") or "unknown"),
        "algorithm": str(bundle.get("algorithm") or manifest.get("algorithm") or type(pipeline).__name__),
    }
