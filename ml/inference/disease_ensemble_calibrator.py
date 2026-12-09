"""Temperature-scaling calibration, multi-frame leaf consensus, and OOD detector."""

from __future__ import annotations

import math
from typing import Sequence


def softmax_with_temperature(logits: Sequence[float], temperature: float = 1.0) -> list[float]:
    """Apply temperature-scaled softmax over raw classifier logits."""
    if not logits:
        raise ValueError("logits cannot be empty.")
    t = max(0.05, float(temperature))
    scaled = [float(x) / t for x in logits]
    m = max(scaled)
    exps = [math.exp(x - m) for x in scaled]
    denom = sum(exps)
    return [round(e / denom, 6) for e in exps]


def expected_calibration_error(
    confidences: Sequence[float],
    correctness: Sequence[bool],
    num_bins: int = 10,
) -> dict:
    """Compute Expected Calibration Error (ECE) and reliability bin breakdown."""
    if len(confidences) != len(correctness) or not confidences:
        raise ValueError("confidences and correctness must be non-empty and equal length.")

    n = len(confidences)
    bins = max(2, min(20, int(num_bins)))
    ece = 0.0
    bin_stats = []

    for b in range(bins):
        lo = b / bins
        hi = (b + 1) / bins
        members = [
            (float(c), 1.0 if y else 0.0)
            for c, y in zip(confidences, correctness)
            if (lo <= float(c) < hi) or (b == bins - 1 and float(c) == 1.0)
        ]
        if not members:
            continue
        avg_conf = sum(m[0] for m in members) / len(members)
        avg_acc = sum(m[1] for m in members) / len(members)
        ece += (len(members) / n) * abs(avg_acc - avg_conf)
        bin_stats.append({
            "bin": f"{lo:.1f}-{hi:.1f}",
            "count": len(members),
            "avg_confidence": round(avg_conf, 4),
            "empirical_accuracy": round(avg_acc, 4),
        })

    return {"samples": n, "ece": round(ece, 5), "bins": bin_stats}


def aggregate_multiframe_leaf_scans(frame_predictions: Sequence[dict]) -> dict:
    """Combine multiple leaf photo probability vectors weighted by image sharpness/area quality."""
    if not frame_predictions:
        raise ValueError("At least one frame prediction is required.")

    class_scores: dict[str, float] = {}
    total_weight = 0.0
    for frame in frame_predictions:
        probs: dict[str, float] = frame.get("probabilities") or {}
        quality = max(0.1, float(frame.get("quality_weight", 1.0)))
        total_weight += quality
        for cls, p in probs.items():
            class_scores[cls] = class_scores.get(cls, 0.0) + float(p) * quality

    if total_weight <= 0 or not class_scores:
        raise ValueError("No valid class probability maps provided.")

    normalized = {cls: score / total_weight for cls, score in class_scores.items()}
    norm_sum = sum(normalized.values()) or 1.0
    probs_final = {cls: round(val / norm_sum, 6) for cls, val in normalized.items()}
    ranked = sorted(probs_final.items(), key=lambda kv: -kv[1])

    entropy = -sum(p * math.log2(max(1e-12, p)) for p in probs_final.values() if p > 0)
    max_ent = math.log2(max(2, len(probs_final)))
    norm_entropy = entropy / max_ent

    top1_cls, top1_p = ranked[0]
    top2_p = ranked[1][1] if len(ranked) > 1 else 0.0
    margin = top1_p - top2_p

    # Out-of-distribution flag when entropy is high and top margin is thin
    ood_flag = norm_entropy > 0.78 or (top1_p < 0.45 and margin < 0.15)
    return {
        "frames_aggregated": len(frame_predictions),
        "consensus_disease": top1_cls,
        "consensus_confidence": round(top1_p, 4),
        "top1_top2_margin": round(margin, 4),
        "normalized_entropy": round(norm_entropy, 4),
        "ood_uncertain_flag": ood_flag,
        "ranked_candidates": [{"class": c, "probability": p} for c, p in ranked[:5]],
    }
