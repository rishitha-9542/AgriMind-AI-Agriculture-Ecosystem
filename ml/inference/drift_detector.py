"""Population Stability Index (PSI) & production feature/prediction drift analyzer."""

from __future__ import annotations

import math

TRAINING_BASELINE_BOUNDS: dict[str, tuple[float, float]] = {
    "nitrogen": (10.0, 140.0),
    "phosphorus": (10.0, 140.0),
    "potassium": (10.0, 150.0),
    "ph": (4.5, 8.8),
    "temperature_c": (10.0, 40.0),
    "humidity_pct": (20.0, 98.0),
    "rainfall_mm": (25.0, 320.0),
}


def compute_histogram_psi(low: float, high: float, actual_vals: list[float], bins: int = 5) -> float:
    """Compare actual feature sample histogram against uniform baseline training coverage."""
    if not actual_vals or high <= low:
        return 0.0
    width = (high - low) / bins
    expected_prop = 1.0 / bins
    counts = [0] * bins
    for val in actual_vals:
        idx = int((val - low) / width)
        idx = max(0, min(bins - 1, idx))
        counts[idx] += 1

    total = len(actual_vals)
    eps = 0.01
    psi = 0.0
    for c in counts:
        actual_prop = max(eps, c / total)
        exp_prop = max(eps, expected_prop)
        psi += (actual_prop - exp_prop) * math.log(actual_prop / exp_prop)
    return round(max(0.0, psi), 4)


def evaluate_model_drift(
    task_type: str,
    *,
    crop_samples: list[dict] | None = None,
    confidences: list[float] | None = None,
) -> dict:
    """Evaluate feature PSI, confidence drift, and retraining necessity."""
    confs = [float(c) for c in (confidences or []) if c is not None]
    sample_size = len(confs)
    avg_conf = round(sum(confs) / sample_size, 4) if sample_size else 0.0

    feature_psi: dict[str, float] = {}
    if task_type == "crop_recommendation" and crop_samples:
        for feat, (lo, hi) in TRAINING_BASELINE_BOUNDS.items():
            vals = [float(s[feat]) for s in crop_samples if s.get(feat) is not None]
            if vals:
                feature_psi[feat] = compute_histogram_psi(lo, hi, vals)
        sample_size = max(sample_size, len(crop_samples))

    if feature_psi:
        overall_psi = round(sum(feature_psi.values()) / len(feature_psi), 4)
    elif sample_size > 0:
        # For vision task, evaluate confidence distribution stability against 0.85 anchor
        low_frac = sum(1 for c in confs if c < 0.7) / sample_size
        overall_psi = round(min(1.0, abs(0.85 - avg_conf) * 2.2 + low_frac * 0.4), 4)
    else:
        overall_psi = 0.0

    if overall_psi >= 0.45 or (sample_size >= 3 and avg_conf < 0.65):
        drift_status = "significant_drift"
        retrain = True
    elif overall_psi >= 0.20 or (sample_size >= 3 and avg_conf < 0.78):
        drift_status = "moderate_shift"
        retrain = False
    else:
        drift_status = "stable"
        retrain = False

    return {
        "sample_size": sample_size,
        "overall_psi": overall_psi,
        "avg_confidence": avg_conf,
        "drift_status": drift_status,
        "retraining_recommended": retrain,
        "feature_psi": feature_psi,
    }
