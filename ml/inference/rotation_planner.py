"""Agronomic multi-season crop rotation, nutrient carryover, and yield sensitivity engine."""

from __future__ import annotations

CROP_PROFILES: dict[str, dict] = {
    "rice": {
        "family": "Poaceae",
        "role": "heavy_feeder",
        "n_delta": -42.0,
        "p_delta": -18.0,
        "k_delta": -32.0,
        "base_yield_t_ha": 4.4,
        "price_per_t": 22500.0,
        "cost_per_ha": 48000.0,
        "ideal_seasons": ("kharif",),
        "rain_sensitivity": 0.9,
    },
    "wheat": {
        "family": "Poaceae",
        "role": "heavy_feeder",
        "n_delta": -38.0,
        "p_delta": -16.0,
        "k_delta": -24.0,
        "base_yield_t_ha": 4.1,
        "price_per_t": 24000.0,
        "cost_per_ha": 42000.0,
        "ideal_seasons": ("rabi",),
        "rain_sensitivity": 0.45,
    },
    "maize": {
        "family": "Poaceae",
        "role": "heavy_feeder",
        "n_delta": -45.0,
        "p_delta": -18.0,
        "k_delta": -26.0,
        "base_yield_t_ha": 5.2,
        "price_per_t": 21500.0,
        "cost_per_ha": 44000.0,
        "ideal_seasons": ("kharif", "rabi"),
        "rain_sensitivity": 0.65,
    },
    "chickpea": {
        "family": "Fabaceae",
        "role": "nitrogen_fixer",
        "n_delta": 26.0,
        "p_delta": -10.0,
        "k_delta": -8.0,
        "base_yield_t_ha": 1.85,
        "price_per_t": 54000.0,
        "cost_per_ha": 32000.0,
        "ideal_seasons": ("rabi",),
        "rain_sensitivity": 0.3,
    },
    "lentil": {
        "family": "Fabaceae",
        "role": "nitrogen_fixer",
        "n_delta": 24.0,
        "p_delta": -9.0,
        "k_delta": -8.0,
        "base_yield_t_ha": 1.6,
        "price_per_t": 62000.0,
        "cost_per_ha": 29000.0,
        "ideal_seasons": ("rabi",),
        "rain_sensitivity": 0.3,
    },
    "mungbean": {
        "family": "Fabaceae",
        "role": "nitrogen_fixer",
        "n_delta": 28.0,
        "p_delta": -8.0,
        "k_delta": -6.0,
        "base_yield_t_ha": 1.35,
        "price_per_t": 78000.0,
        "cost_per_ha": 26000.0,
        "ideal_seasons": ("zaid", "kharif"),
        "rain_sensitivity": 0.35,
    },
    "soybean": {
        "family": "Fabaceae",
        "role": "nitrogen_fixer",
        "n_delta": 22.0,
        "p_delta": -12.0,
        "k_delta": -14.0,
        "base_yield_t_ha": 2.4,
        "price_per_t": 48000.0,
        "cost_per_ha": 36000.0,
        "ideal_seasons": ("kharif",),
        "rain_sensitivity": 0.55,
    },
    "groundnut": {
        "family": "Fabaceae",
        "role": "nitrogen_fixer",
        "n_delta": 20.0,
        "p_delta": -12.0,
        "k_delta": -15.0,
        "base_yield_t_ha": 2.6,
        "price_per_t": 63000.0,
        "cost_per_ha": 43000.0,
        "ideal_seasons": ("kharif", "zaid"),
        "rain_sensitivity": 0.45,
    },
    "mustard": {
        "family": "Brassicaceae",
        "role": "biofumigant",
        "n_delta": -20.0,
        "p_delta": -14.0,
        "k_delta": -12.0,
        "base_yield_t_ha": 2.0,
        "price_per_t": 56500.0,
        "cost_per_ha": 31000.0,
        "ideal_seasons": ("rabi",),
        "rain_sensitivity": 0.35,
    },
    "cotton": {
        "family": "Malvaceae",
        "role": "deep_taproot",
        "n_delta": -32.0,
        "p_delta": -16.0,
        "k_delta": -24.0,
        "base_yield_t_ha": 2.3,
        "price_per_t": 68000.0,
        "cost_per_ha": 52000.0,
        "ideal_seasons": ("kharif",),
        "rain_sensitivity": 0.55,
    },
    "tomato": {
        "family": "Solanaceae",
        "role": "high_value_horticulture",
        "n_delta": -35.0,
        "p_delta": -20.0,
        "k_delta": -30.0,
        "base_yield_t_ha": 26.0,
        "price_per_t": 11000.0,
        "cost_per_ha": 95000.0,
        "ideal_seasons": ("rabi", "zaid", "kharif"),
        "rain_sensitivity": 0.6,
    },
    "onion": {
        "family": "Amaryllidaceae",
        "role": "shallow_bulb",
        "n_delta": -24.0,
        "p_delta": -15.0,
        "k_delta": -22.0,
        "base_yield_t_ha": 22.0,
        "price_per_t": 14000.0,
        "cost_per_ha": 88000.0,
        "ideal_seasons": ("rabi", "kharif"),
        "rain_sensitivity": 0.55,
    },
}

DEFAULT_CROP_PROFILE = {
    "family": "General",
    "role": "moderate_feeder",
    "n_delta": -22.0,
    "p_delta": -12.0,
    "k_delta": -15.0,
    "base_yield_t_ha": 3.0,
    "price_per_t": 28000.0,
    "cost_per_ha": 40000.0,
    "ideal_seasons": ("kharif", "rabi"),
    "rain_sensitivity": 0.5,
}


def get_crop_profile(crop_name: str) -> dict:
    key = crop_name.strip().lower()
    return CROP_PROFILES.get(key, DEFAULT_CROP_PROFILE)


def evaluate_rotation_sequence(
    crops: list[str],
    season_labels: list[str],
    baseline_n: float,
    baseline_p: float,
    baseline_k: float,
    area_ha: float = 1.0,
) -> dict:
    """Evaluate a multi-season crop rotation plan for agronomic sustainability & economics."""
    n_cur, p_cur, k_cur = float(baseline_n), float(baseline_p), float(baseline_k)
    score = 72.0
    seasons_out = []
    rationale: list[str] = []
    total_revenue = 0.0
    total_cost = 0.0
    total_n_credit = 0.0

    prev_family = None
    prev_role = None

    for idx, crop in enumerate(crops):
        s_label = season_labels[idx] if idx < len(season_labels) else f"Season {idx + 1}"
        prof = get_crop_profile(crop)
        family = prof["family"]
        role = prof["role"]

        pest_break = False
        advisories: list[str] = []

        if prev_family and family == prev_family:
            score -= 18.0
            advisories.append(
                f"Back-to-back {family} family increases soil-borne disease and root nematode carryover."
            )
            rationale.append(f"Season {idx + 1} ({crop}) repeats {family} family (-18 penalty).")
        elif prev_family:
            score += 6.0
            pest_break = True

        if prev_role == "heavy_feeder" and role == "nitrogen_fixer":
            score += 10.0
            advisories.append("Legume symbiosis restores bio-available nitrogen for next cereal crop.")
            rationale.append(f"Season {idx + 1} ({crop}) follows heavy feeder with nitrogen fixation (+10 bonus).")
        elif prev_role == "nitrogen_fixer" and role == "heavy_feeder":
            score += 6.0
            advisories.append("Cereal benefits from carryover nitrogen credit (+15-25 kg N/ha).")
        elif prev_role == "biofumigant" and family == "Solanaceae":
            score += 8.0
            advisories.append("Brassica biofumigation suppresses bacterial wilt prior to solanaceous planting.")

        # Apply nutrient carryover
        n_before = n_cur
        n_cur = max(10.0, n_cur + prof["n_delta"])
        p_cur = max(5.0, p_cur + prof["p_delta"])
        k_cur = max(10.0, k_cur + prof["k_delta"])

        if prof["n_delta"] > 0:
            total_n_credit += prof["n_delta"]

        # Yield adjustment from nutrient sufficiency & break-crop synergy
        sufficiency = min(1.12, max(0.72, (min(n_before, 95.0) / 80.0) * 0.4 + 0.65))
        if pest_break:
            sufficiency = min(1.15, sufficiency + 0.05)

        exp_yield = round(prof["base_yield_t_ha"] * sufficiency, 2)
        rev = round(exp_yield * prof["price_per_t"] * area_ha, 2)
        cost = round(prof["cost_per_ha"] * area_ha, 2)
        if prof["n_delta"] > 0:
            cost = round(cost * 0.96, 2)

        total_revenue += rev
        total_cost += cost

        if n_cur < 30.0:
            advisories.append(f"Low projected residual nitrogen ({n_cur:.1f} kg/ha); add compost or legume cover crop.")

        seasons_out.append(
            {
                "season_index": idx + 1,
                "season_label": s_label,
                "crop_name": crop.strip().title(),
                "botanical_family": family,
                "expected_yield_t_ha": exp_yield,
                "estimated_revenue": rev,
                "estimated_cost": cost,
                "n_delta_kg_ha": prof["n_delta"],
                "p_delta_kg_ha": prof["p_delta"],
                "k_delta_kg_ha": prof["k_delta"],
                "pest_break_bonus": pest_break,
                "advisory_notes": " ".join(advisories) or "Balanced crop sequence transition.",
            }
        )
        prev_family = family
        prev_role = role

    if any(s["botanical_family"] == "Fabaceae" for s in seasons_out):
        score += 5.0
    else:
        score -= 8.0
        rationale.append("No legume phase in cycle; long-term synthetic urea dependence remains elevated (-8).")

    final_score = round(max(10.0, min(99.0, score)), 2)
    return {
        "rotation_score": final_score,
        "nitrogen_credit_kg_ha": round(total_n_credit, 2),
        "projected_net_margin": round(total_revenue - total_cost, 2),
        "projected_total_revenue": round(total_revenue, 2),
        "projected_total_cost": round(total_cost, 2),
        "ending_npk": {"nitrogen": round(n_cur, 1), "phosphorus": round(p_cur, 1), "potassium": round(k_cur, 1)},
        "rationale": rationale or ["Diverse botanical rotation improves soil microbiome and suppresses pests."],
        "seasons": seasons_out,
    }


def suggest_optimal_rotation(
    current_crop: str | None,
    baseline_n: float,
    baseline_p: float,
    baseline_k: float,
    area_ha: float = 1.0,
) -> dict:
    """Suggest an agronomic 3-season Kharif -> Rabi -> Zaid sequence avoiding family repetition."""
    curr = (current_crop or "").strip().lower()
    curr_family = get_crop_profile(curr)["family"] if curr else None

    if curr_family == "Poaceae":
        seq = ["Soybean", "Wheat", "Mungbean"]
    elif curr_family == "Fabaceae":
        seq = ["Rice", "Mustard", "Onion"]
    elif curr_family == "Solanaceae":
        seq = ["Mustard", "Maize", "Chickpea"]
    else:
        seq = ["Rice", "Chickpea", "Mungbean"]

    return evaluate_rotation_sequence(
        crops=seq,
        season_labels=["Kharif", "Rabi", "Zaid"],
        baseline_n=baseline_n,
        baseline_p=baseline_p,
        baseline_k=baseline_k,
        area_ha=area_ha,
    )


def simulate_yield_scenarios(
    crop_name: str,
    area_ha: float,
    rainfall_deviation_pct: float = 0.0,
    input_cost_inflation_pct: float = 0.0,
    market_price_shift_pct: float = 0.0,
) -> dict:
    """Compute stress-test scenarios (Dry Shock, Base, Optimal Monsoon) for a crop."""
    prof = get_crop_profile(crop_name)
    base_yield = prof["base_yield_t_ha"]
    sens = prof["rain_sensitivity"]

    scenarios = []
    for label, rain_pct, cost_pct, price_pct in (
        ("Drought Stress", rainfall_deviation_pct - 25.0, input_cost_inflation_pct + 8.0, market_price_shift_pct + 5.0),
        ("Expected Baseline", rainfall_deviation_pct, input_cost_inflation_pct, market_price_shift_pct),
        ("Favorable Monsoon", rainfall_deviation_pct + 15.0, input_cost_inflation_pct - 3.0, market_price_shift_pct),
    ):
        yield_mult = max(0.45, min(1.22, 1.0 + (rain_pct / 100.0) * sens * 0.85))
        y_t_ha = round(base_yield * yield_mult, 2)
        rev = round(y_t_ha * area_ha * prof["price_per_t"] * (1.0 + price_pct / 100.0), 2)
        cost = round(prof["cost_per_ha"] * area_ha * (1.0 + cost_pct / 100.0), 2)
        scenarios.append(
            {
                "scenario": label,
                "expected_yield_t_ha": y_t_ha,
                "total_tonnes": round(y_t_ha * area_ha, 2),
                "projected_revenue": rev,
                "projected_cost": cost,
                "projected_margin": round(rev - cost, 2),
            }
        )

    return {
        "crop_name": crop_name.strip().title(),
        "area_ha": round(area_ha, 2),
        "scenarios": scenarios,
    }
