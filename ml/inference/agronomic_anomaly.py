"""Statistical Z-score and IQR multivariate agronomic anomaly detector."""

from __future__ import annotations

import statistics


def detect_metric_anomalies(
    points: list[dict],
    *,
    metric_name: str,
    domain: str,
    unit: str = "",
    z_threshold: float = 1.65,
    min_points: int = 4,
) -> list[dict]:
    """Identify statistical outlier observations across soil, water, or disease metrics."""
    valid = [p for p in points if p.get("value") is not None]
    if len(valid) < min_points:
        return []

    values = [float(p["value"]) for p in valid]
    mean = statistics.mean(values)
    stdev = statistics.pstdev(values)

    sorted_vals = sorted(values)
    n = len(sorted_vals)
    q1 = sorted_vals[n // 4]
    q3 = sorted_vals[(3 * n) // 4]
    iqr = max(0.0, q3 - q1)
    upper_iqr = q3 + 1.5 * iqr
    lower_iqr = q1 - 1.5 * iqr

    flags: list[dict] = []
    for pt in valid:
        val = float(pt["value"])
        z = round((val - mean) / stdev, 2) if stdev > 1e-6 else 0.0
        iqr_outlier = iqr > 1e-6 and (val > upper_iqr or val < lower_iqr)
        if abs(z) < z_threshold and not iqr_outlier:
            continue

        abs_z = abs(z)
        if abs_z >= 2.6 or (stdev > 1e-6 and abs(val - mean) >= 2.8 * stdev):
            severity = "critical"
        elif abs_z >= 2.0 or iqr_outlier:
            severity = "high"
        else:
            severity = "watch"

        direction = "spike" if val >= mean else "drop"
        unit_str = f" {unit}".rstrip()
        summary = (
            f"Detected {domain} {metric_name.replace('_', ' ')} {direction}: "
            f"{round(val, 2)}{unit_str} vs baseline {round(mean, 2)}{unit_str} (z={z})."
        )
        flags.append(
            {
                "domain": domain,
                "metric_name": metric_name,
                "plot_id": pt.get("plot_id"),
                "observed_value": round(val, 2),
                "baseline_mean": round(mean, 2),
                "z_score": z,
                "severity": severity,
                "summary": summary,
            }
        )

    # Return highest magnitude anomalies first, capped to avoid alert fatigue
    flags.sort(key=lambda f: abs(f["z_score"]), reverse=True)
    return flags[:5]
