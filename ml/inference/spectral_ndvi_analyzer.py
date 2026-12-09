"""Multispectral satellite & drone vegetation index, stress zoning, and phenology analyzer."""

from __future__ import annotations

import math
from statistics import mean, stdev
from typing import Sequence


def _safe_ratio(num: float, den: float, eps: float = 1e-6) -> float:
    if abs(den) < eps:
        return 0.0
    return max(-1.0, min(1.0, num / den))


def compute_pixel_indices(
    red: float,
    green: float,
    blue: float,
    nir: float,
    red_edge: float | None = None,
    swir: float | None = None,
) -> dict[str, float]:
    """Compute core agronomic vegetation & moisture indices from surface reflectance (0..1)."""
    r = max(0.0, min(1.0, float(red)))
    g = max(0.0, min(1.0, float(green)))
    b = max(0.0, min(1.0, float(blue)))
    n = max(0.0, min(1.0, float(nir)))
    re = max(0.0, min(1.0, float(red_edge))) if red_edge is not None else (0.65 * r + 0.35 * n)
    sw = max(0.0, min(1.0, float(swir))) if swir is not None else max(0.02, r * 1.15)

    ndvi = _safe_ratio(n - r, n + r)
    gndvi = _safe_ratio(n - g, n + g)
    ndre = _safe_ratio(n - re, n + re)
    savi = max(-1.5, min(1.5, 1.5 * _safe_ratio(n - r, n + r + 0.5)))
    evi_den = n + 6.0 * r - 7.5 * b + 1.0
    evi = max(-1.0, min(1.0, 2.5 * (n - r) / evi_den)) if abs(evi_den) > 1e-4 else 0.0
    ndwi = _safe_ratio(n - sw, n + sw)

    return {
        "ndvi": round(ndvi, 4),
        "gndvi": round(gndvi, 4),
        "ndre": round(ndre, 4),
        "savi": round(savi, 4),
        "evi": round(evi, 4),
        "ndwi": round(ndwi, 4),
    }


def classify_canopy_vigor(ndvi: float, ndre: float, ndwi: float) -> str:
    """Classify pixel/zone canopy health using combined vigor, chlorophyll, and water indices."""
    if ndvi < 0.22:
        return "bare_or_severe_stress"
    if ndwi < -0.10 and ndvi < 0.50:
        return "water_stressed"
    if ndre < 0.20 and ndvi >= 0.35:
        return "chlorophyll_nitrogen_deficit"
    if ndvi >= 0.65 and ndre >= 0.32:
        return "dense_healthy"
    return "moderate_vigor"


def analyze_band_grid(pixels: Sequence[dict]) -> dict:
    """Analyze a multispectral pixel/grid batch with cloud-masking and stress hotspot stats."""
    if not pixels:
        raise ValueError("At least one multispectral observation pixel is required.")

    valid_indices = []
    zone_counts: dict[str, int] = {}
    cloud_masked = 0
    stress_zones = []

    for idx, px in enumerate(pixels):
        if px.get("cloud_mask") or float(px.get("blue", 0.05)) > 0.38:
            cloud_masked += 1
            continue
        metrics = compute_pixel_indices(
            red=px["red"],
            green=px["green"],
            blue=px.get("blue", 0.05),
            nir=px["nir"],
            red_edge=px.get("red_edge"),
            swir=px.get("swir"),
        )
        vigor = classify_canopy_vigor(metrics["ndvi"], metrics["ndre"], metrics["ndwi"])
        zone_counts[vigor] = zone_counts.get(vigor, 0) + 1
        valid_indices.append(metrics)
        if vigor in ("bare_or_severe_stress", "water_stressed", "chlorophyll_nitrogen_deficit"):
            stress_zones.append({
                "cell_id": px.get("cell_id", f"cell_{idx + 1}"),
                "vigor_class": vigor,
                **metrics,
            })

    if not valid_indices:
        return {
            "total_pixels": len(pixels),
            "cloud_masked_pixels": cloud_masked,
            "valid_pixels": 0,
            "cloud_cover_pct": 100.0,
            "means": {},
            "vigor_distribution": {},
            "stress_hotspots": [],
        }

    ndvi_vals = [m["ndvi"] for m in valid_indices]
    ndre_vals = [m["ndre"] for m in valid_indices]
    ndwi_vals = [m["ndwi"] for m in valid_indices]
    evi_vals = [m["evi"] for m in valid_indices]

    return {
        "total_pixels": len(pixels),
        "cloud_masked_pixels": cloud_masked,
        "valid_pixels": len(valid_indices),
        "cloud_cover_pct": round((cloud_masked / len(pixels)) * 100.0, 2),
        "means": {
            "ndvi": round(mean(ndvi_vals), 4),
            "ndre": round(mean(ndre_vals), 4),
            "ndwi": round(mean(ndwi_vals), 4),
            "evi": round(mean(evi_vals), 4),
            "ndvi_std": round(stdev(ndvi_vals), 4) if len(ndvi_vals) > 1 else 0.0,
        },
        "vigor_distribution": {
            k: round((v / len(valid_indices)) * 100.0, 2) for k, v in sorted(zone_counts.items())
        },
        "stress_hotspots": stress_zones[:25],
    }


def analyze_phenology_series(observations: Sequence[dict]) -> dict:
    """Detect green-up, peak vigor, senescence slope, and anomalies from dated NDVI passes."""
    ordered = sorted(observations, key=lambda x: int(x["days_after_sowing"]))
    if len(ordered) < 2:
        raise ValueError("At least two dated NDVI observations are required for phenology analysis.")

    das = [int(o["days_after_sowing"]) for o in ordered]
    vals = [float(o["ndvi"]) for o in ordered]
    peak_idx = max(range(len(vals)), key=lambda i: vals[i])

    # Trapezoidal area under NDVI curve (integrated greenness proxy)
    auc = 0.0
    sharp_drops = []
    for i in range(1, len(ordered)):
        dt = max(1, das[i] - das[i - 1])
        auc += 0.5 * (vals[i] + vals[i - 1]) * dt
        rate = (vals[i] - vals[i - 1]) / dt
        if rate <= -0.015 and das[i] < das[peak_idx] + 25:
            sharp_drops.append({
                "from_das": das[i - 1],
                "to_das": das[i],
                "ndvi_drop": round(vals[i] - vals[i - 1], 4),
                "daily_rate": round(rate, 5),
            })

    current_ndvi = vals[-1]
    prev_ndvi = vals[-2]
    slope_recent = (current_ndvi - prev_ndvi) / max(1, das[-1] - das[-2])
    if current_ndvi >= 0.65 and abs(slope_recent) < 0.005:
        phase = "peak_canopy"
    elif slope_recent > 0.004:
        phase = "vegetative_greenup"
    elif slope_recent < -0.006:
        phase = "senescence_or_stress"
    else:
        phase = "stable_plateau"

    return {
        "observation_count": len(ordered),
        "latest_das": das[-1],
        "latest_ndvi": round(current_ndvi, 4),
        "peak_ndvi": round(vals[peak_idx], 4),
        "peak_das": das[peak_idx],
        "integrated_ndvi_days": round(auc, 2),
        "recent_daily_slope": round(slope_recent, 5),
        "phenology_phase": phase,
        "abrupt_vigor_drops": sharp_drops,
    }
