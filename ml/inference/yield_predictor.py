"""Multi-factor agronomic crop yield quantile predictor (P10 / P50 / P90)."""

from __future__ import annotations

CROP_YIELD_BASELINES: dict[str, dict] = {
    "wheat": {"base_kg_acre": 1850.0, "price_per_kg": 24.0, "opt_n": 110.0, "opt_rain": 350.0},
    "rice": {"base_kg_acre": 2100.0, "price_per_kg": 22.5, "opt_n": 115.0, "opt_rain": 900.0},
    "maize": {"base_kg_acre": 2200.0, "price_per_kg": 21.0, "opt_n": 120.0, "opt_rain": 550.0},
    "soybean": {"base_kg_acre": 980.0, "price_per_kg": 48.0, "opt_n": 45.0, "opt_rain": 600.0},
    "cotton": {"base_kg_acre": 850.0, "price_per_kg": 66.0, "opt_n": 100.0, "opt_rain": 650.0},
    "chickpea": {"base_kg_acre": 760.0, "price_per_kg": 56.0, "opt_n": 30.0, "opt_rain": 280.0},
    "tomato": {"base_kg_acre": 9500.0, "price_per_kg": 18.0, "opt_n": 110.0, "opt_rain": 500.0},
    "mustard": {"base_kg_acre": 820.0, "price_per_kg": 54.0, "opt_n": 75.0, "opt_rain": 240.0},
}

DEFAULT_BASELINE = {"base_kg_acre": 1400.0, "price_per_kg": 30.0, "opt_n": 90.0, "opt_rain": 500.0}


def forecast_crop_yield_bands(
    crop_name: str,
    area_acres: float,
    *,
    nitrogen_kg_ha: float = 80.0,
    phosphorus_kg_ha: float = 40.0,
    potassium_kg_ha: float = 55.0,
    soil_ph: float = 6.6,
    gdd_accumulated: float | None = None,
    rainfall_mm: float = 400.0,
    active_outbreaks: int = 0,
    irrigated: bool = True,
) -> dict:
    """Compute quantile yield expectations (P10/P50/P90) and actionable yield-gap factors."""
    profile = CROP_YIELD_BASELINES.get((crop_name or "").strip().lower(), DEFAULT_BASELINE)
    base_kg_ac = profile["base_kg_acre"]

    n_ratio = min(1.12, max(0.55, float(nitrogen_kg_ha) / max(1.0, profile["opt_n"])))
    p_factor = 1.0 if float(phosphorus_kg_ha) >= 28.0 else 0.90
    k_factor = 1.0 if float(potassium_kg_ha) >= 35.0 else 0.92
    ph_dist = abs(float(soil_ph) - 6.6)
    ph_factor = 1.0 if ph_dist <= 0.9 else max(0.75, 1.0 - (ph_dist - 0.9) * 0.14)
    fertility_mult = round(n_ratio * p_factor * k_factor * ph_factor, 4)

    rain_gap = abs(float(rainfall_mm) - profile["opt_rain"]) / max(100.0, profile["opt_rain"])
    moisture_mult = 1.0 if irrigated else max(0.65, 1.0 - rain_gap * 0.35)

    disease_mult = max(0.70, 1.0 - active_outbreaks * 0.08)
    gdd_boost = 1.04 if (gdd_accumulated is not None and gdd_accumulated >= 1100.0) else 1.0

    p50_kg_acre = round(base_kg_ac * fertility_mult * moisture_mult * disease_mult * gdd_boost, 2)
    uncertainty_pct = round(10.0 + (6.0 if not irrigated else 0.0) + min(10.0, active_outbreaks * 4.0), 1)
    spread = uncertainty_pct / 100.0
    p10_kg_acre = round(p50_kg_acre * (1.0 - spread), 2)
    p90_kg_acre = round(p50_kg_acre * (1.0 + spread * 0.85), 2)

    area = max(0.1, float(area_acres))
    p50_total_kg = round(p50_kg_acre * area, 1)
    est_revenue_p50 = round(p50_total_kg * profile["price_per_kg"], 2)

    boosters = []
    if n_ratio < 0.92:
        boosters.append("Nitrogen below target; split urea / bio-fertilizer top-dressing can recover +8-12% yield.")
    if ph_factor < 0.95:
        boosters.append("Soil pH slightly off optimal 5.7-7.5 window; buffer with lime or gypsum.")
    if active_outbreaks > 0:
        boosters.append(f"{active_outbreaks} regional outbreak alert(s) detected; schedule preventive spray check.")
    if not boosters:
        boosters.append("Agronomic fertility and moisture indicators are aligned near P90 potential.")

    return {
        "p10_kg_per_acre": p10_kg_acre,
        "p50_kg_per_acre": p50_kg_acre,
        "p90_kg_per_acre": p90_kg_acre,
        "p50_total_kg": p50_total_kg,
        "estimated_revenue_inr_p50": est_revenue_p50,
        "fertility_multiplier": fertility_mult,
        "moisture_multiplier": round(moisture_mult, 4),
        "disease_penalty_multiplier": round(disease_mult, 4),
        "uncertainty_band_pct": uncertainty_pct,
        "yield_gap_advice": boosters,
    }
