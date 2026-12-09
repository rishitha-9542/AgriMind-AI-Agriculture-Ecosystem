"""Insect pest Growing Degree-Day (GDD) lifecycle & pathogen sporulation risk engine."""

from __future__ import annotations

from typing import Sequence

PEST_THERMAL_PROFILES: dict[str, dict] = {
    "fall_armyworm": {
        "common_name": "Fall Armyworm (Spodoptera frugiperda)",
        "t_base_c": 10.9,
        "t_upper_c": 34.0,
        "egg_hatch_gdd": 42.0,
        "early_instar_gdd": 145.0,
        "late_instar_gdd": 295.0,
        "pupation_gdd": 410.0,
        "adult_emergence_gdd": 560.0,
        "target_crops": ["maize", "sorghum", "rice"],
        "ipm_action_window": "Target early instars (45-160 GDD) before whorl boring.",
    },
    "pink_bollworm": {
        "common_name": "Pink Bollworm (Pectinophora gossypiella)",
        "t_base_c": 12.0,
        "t_upper_c": 35.0,
        "egg_hatch_gdd": 55.0,
        "early_instar_gdd": 170.0,
        "late_instar_gdd": 330.0,
        "pupation_gdd": 450.0,
        "adult_emergence_gdd": 610.0,
        "target_crops": ["cotton"],
        "ipm_action_window": "Install pheromone traps at 50 GDD; spray neem/ovicide at 60-170 GDD.",
    },
    "rice_stem_borer": {
        "common_name": "Yellow Stem Borer (Scirpophaga incertulas)",
        "t_base_c": 10.0,
        "t_upper_c": 33.0,
        "egg_hatch_gdd": 65.0,
        "early_instar_gdd": 180.0,
        "late_instar_gdd": 360.0,
        "pupation_gdd": 490.0,
        "adult_emergence_gdd": 640.0,
        "target_crops": ["rice"],
        "ipm_action_window": "Release Trichogramma egg cards at 20-70 GDD post-moth peak.",
    },
    "mustard_aphid": {
        "common_name": "Mustard Aphid (Lipaphis erysimi)",
        "t_base_c": 5.0,
        "t_upper_c": 28.0,
        "egg_hatch_gdd": 30.0,
        "early_instar_gdd": 95.0,
        "late_instar_gdd": 150.0,
        "pupation_gdd": 185.0,
        "adult_emergence_gdd": 220.0,
        "target_crops": ["mustard", "rapeseed", "cabbage"],
        "ipm_action_window": "Monitor colony density at 90-160 GDD; conserve ladybird predators.",
    },
}


def daily_gdd(t_min_c: float, t_max_c: float, t_base_c: float, t_upper_c: float) -> float:
    """Compute horizontal-cutoff Growing Degree-Days for a single day."""
    tmin_adj = max(t_base_c, min(t_upper_c, float(t_min_c)))
    tmax_adj = max(t_base_c, min(t_upper_c, float(t_max_c)))
    t_avg = 0.5 * (tmin_adj + tmax_adj)
    return max(0.0, round(t_avg - t_base_c, 3))


def simulate_pest_lifecycle(
    pest_key: str,
    daily_temps: Sequence[dict],
    starting_gdd: float = 0.0,
) -> dict:
    """Accumulate thermal GDD from biofix and classify active pest instar stage & spray urgency."""
    key = pest_key.strip().lower()
    if key not in PEST_THERMAL_PROFILES:
        raise ValueError(f"Unsupported pest profile '{pest_key}'.")
    profile = PEST_THERMAL_PROFILES[key]

    cum_gdd = max(0.0, float(starting_gdd))
    trajectory = []
    for idx, day in enumerate(daily_temps, start=1):
        inc = daily_gdd(day["t_min_c"], day["t_max_c"], profile["t_base_c"], profile["t_upper_c"])
        cum_gdd += inc
        trajectory.append({"day": idx, "daily_gdd": inc, "cumulative_gdd": round(cum_gdd, 2)})

    gen_len = profile["adult_emergence_gdd"]
    generation_num = int(cum_gdd // gen_len) + 1
    gen_gdd = cum_gdd % gen_len

    if gen_gdd < profile["egg_hatch_gdd"]:
        stage = "egg_incubation"
        urgency = "low"
    elif gen_gdd < profile["early_instar_gdd"]:
        stage = "early_instar_vulnerable"
        urgency = "high"
    elif gen_gdd < profile["late_instar_gdd"]:
        stage = "late_instar_damaging"
        urgency = "critical"
    elif gen_gdd < profile["pupation_gdd"]:
        stage = "pupation"
        urgency = "moderate"
    else:
        stage = "adult_flight_oviposition"
        urgency = "moderate"

    return {
        "pest_key": key,
        "common_name": profile["common_name"],
        "generation_number": generation_num,
        "cumulative_gdd": round(cum_gdd, 2),
        "generation_gdd": round(gen_gdd, 2),
        "current_stage": stage,
        "action_urgency": urgency,
        "ipm_guidance": profile["ipm_action_window"],
        "daily_trajectory": trajectory,
    }


def evaluate_smith_period_blight_risk(hourly_or_daily_periods: Sequence[dict]) -> dict:
    """Evaluate modified Smith-period late-blight risk (consec. days Tmin>=10C and RH>=88% >=11h)."""
    consecutive = 0
    full_periods = 0
    near_periods = 0
    alerts = []

    for idx, row in enumerate(periods := list(hourly_or_daily_periods), start=1):
        t_min = float(row.get("t_min_c", 0.0))
        rh_high_hours = float(row.get("hours_rh_ge_88", 0.0))
        qualifies = t_min >= 10.0 and rh_high_hours >= 11.0
        near = t_min >= 9.5 and rh_high_hours >= 8.0

        if qualifies:
            consecutive += 1
        else:
            consecutive = 0

        if consecutive >= 2:
            full_periods += 1
            alerts.append({"day": idx, "level": "full_smith_period", "t_min_c": t_min, "hours_rh_ge_88": rh_high_hours})
        elif near:
            near_periods += 1

    risk_level = "critical" if full_periods >= 1 else ("elevated" if near_periods >= 2 else "low")
    return {
        "days_evaluated": len(periods),
        "full_smith_periods": full_periods,
        "near_miss_days": near_periods,
        "blight_risk_level": risk_level,
        "alerts": alerts,
    }
