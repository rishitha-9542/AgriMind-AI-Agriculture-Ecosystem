"""Temporal soil-health nutrient regression, depletion velocity & degradation risk intelligence."""

from __future__ import annotations

from datetime import date

TRACKED_METRICS = (
    ("nitrogen_kg_ha", "Nitrogen (kg/ha)", "higher_is_good"),
    ("phosphorus_kg_ha", "Phosphorus (kg/ha)", "higher_is_good"),
    ("potassium_kg_ha", "Potassium (kg/ha)", "higher_is_good"),
    ("organic_carbon_pct", "Organic Carbon (%)", "higher_is_good"),
    ("ph", "Soil pH", "neutral_65"),
    ("ec_ds_m", "Salinity EC (dS/m)", "lower_is_good"),
)


def compute_linear_slope(points: list[tuple[float, float]]) -> float:
    """Ordinary least squares slope (delta y per unit x) over chronological coordinates."""
    if len(points) < 2:
        return 0.0
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    mean_x = sum(xs) / len(xs)
    mean_y = sum(ys) / len(ys)
    denom = sum((x - mean_x) ** 2 for x in xs)
    if denom <= 1e-9:
        return 0.0
    numer = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    return numer / denom


def analyze_soil_health_trends(soil_tests: list[dict]) -> dict:
    """Compute longitudinal nutrient velocities, trajectory score, and degradation alerts."""
    if not soil_tests:
        return {
            "sample_count": 0,
            "trajectory_score": 50.0,
            "trajectory_status": "insufficient_data",
            "metric_trends": [],
            "early_warnings": ["Record at least two dated soil tests to compute nutrient regression slopes."],
        }

    ordered = sorted(soil_tests, key=lambda row: str(row.get("sample_date") or ""))
    start_date = date.fromisoformat(str(ordered[0]["sample_date"]))

    metric_trends = []
    warnings = []
    penalty_pts = 0.0

    for key, label, mode in TRACKED_METRICS:
        series = []
        for row in ordered:
            val = row.get(key)
            if val is None:
                continue
            dt = date.fromisoformat(str(row["sample_date"]))
            days = float(max(0, (dt - start_date).days))
            series.append((days, float(val)))

        if not series:
            continue

        first_val = series[0][1]
        latest_val = series[-1][1]
        delta = round(latest_val - first_val, 3)
        slope_per_day = compute_linear_slope(series)
        slope_per_30d = round(slope_per_day * 30.0, 3)

        if len(series) < 2 or abs(slope_per_30d) < 0.01:
            direction = "stable"
        elif mode == "higher_is_good":
            direction = "improving" if slope_per_30d > 0 else "declining"
        elif mode == "lower_is_good":
            direction = "improving" if slope_per_30d < 0 else "declining"
        else:
            dist_first = abs(first_val - 6.6)
            dist_last = abs(latest_val - 6.6)
            direction = "improving" if dist_last < dist_first else ("stable" if abs(dist_last - dist_first) < 0.05 else "declining")

        if key == "nitrogen_kg_ha" and slope_per_30d <= -4.0:
            warnings.append(f"Rapid Nitrogen depletion ({slope_per_30d:+.2f} kg/ha per 30d); schedule legume or split N top-dressing.")
            penalty_pts += 15.0
        elif key == "organic_carbon_pct" and slope_per_30d <= -0.03:
            warnings.append("Soil organic carbon is declining; incorporate FYM, compost, or cover-crop residue.")
            penalty_pts += 14.0
        elif key == "ec_ds_m" and (latest_val >= 2.0 or slope_per_30d >= 0.15):
            warnings.append(f"Salinity rising (EC {latest_val:.2f} dS/m, {slope_per_30d:+.2f}/30d); flush root zone with low-EC water.")
            penalty_pts += 16.0
        elif key == "ph" and direction == "declining" and abs(delta) >= 0.3:
            warnings.append(f"Soil pH drifting away from neutral ({first_val:.2f} -> {latest_val:.2f}); plan lime/gypsum amendment.")
            penalty_pts += 12.0

        metric_trends.append(
            {
                "metric": key,
                "label": label,
                "samples_used": len(series),
                "first_value": round(first_val, 3),
                "latest_value": round(latest_val, 3),
                "total_delta": delta,
                "slope_per_30d": slope_per_30d,
                "direction": direction,
            }
        )

    if len(ordered) < 2:
        status = "single_baseline"
        warnings.append("Only 1 soil sample recorded so far; log follow-up tests next season for slope confidence.")
        score = 70.0
    else:
        score = round(max(10.0, min(100.0, 92.0 - penalty_pts)), 1)
        status = "healthy_improving" if score >= 80.0 else ("watch" if score >= 60.0 else "degrading")

    return {
        "sample_count": len(ordered),
        "span_days": max(0, (date.fromisoformat(str(ordered[-1]["sample_date"])) - start_date).days),
        "trajectory_score": score,
        "trajectory_status": status,
        "metric_trends": metric_trends,
        "early_warnings": warnings,
    }
