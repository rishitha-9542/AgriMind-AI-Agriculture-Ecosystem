"""Q10 Arrhenius post-harvest cold-chain shelf-life & respiration heat kinetics."""

from __future__ import annotations

from typing import Sequence

COMMODITY_KINETICS: dict[str, dict] = {
    "tomato": {"opt_temp_c": 12.5, "base_shelf_days": 14.0, "q10": 2.2, "chill_threshold_c": 9.0, "resp_w_per_t_at_10c": 42.0},
    "mango": {"opt_temp_c": 12.0, "base_shelf_days": 18.0, "q10": 2.4, "chill_threshold_c": 10.0, "resp_w_per_t_at_10c": 55.0},
    "potato": {"opt_temp_c": 4.0, "base_shelf_days": 150.0, "q10": 1.9, "chill_threshold_c": 1.5, "resp_w_per_t_at_10c": 18.0},
    "onion": {"opt_temp_c": 1.0, "base_shelf_days": 180.0, "q10": 1.8, "chill_threshold_c": -0.5, "resp_w_per_t_at_10c": 14.0},
    "banana": {"opt_temp_c": 13.5, "base_shelf_days": 16.0, "q10": 2.3, "chill_threshold_c": 11.5, "resp_w_per_t_at_10c": 48.0},
    "spinach": {"opt_temp_c": 0.5, "base_shelf_days": 10.0, "q10": 2.6, "chill_threshold_c": -0.3, "resp_w_per_t_at_10c": 110.0},
    "grape": {"opt_temp_c": 0.5, "base_shelf_days": 45.0, "q10": 2.1, "chill_threshold_c": -1.0, "resp_w_per_t_at_10c": 22.0},
    "strawberry": {"opt_temp_c": 0.5, "base_shelf_days": 7.0, "q10": 2.7, "chill_threshold_c": -0.5, "resp_w_per_t_at_10c": 135.0},
}


def simulate_cold_chain_quality(
    commodity: str,
    hourly_temps_c: Sequence[float],
    lot_mass_tonnes: float = 5.0,
) -> dict:
    """Integrate Q10 quality loss, chilling injury hours, and cumulative respiration heat load."""
    key = commodity.strip().lower()
    cfg = COMMODITY_KINETICS.get(key)
    if not cfg:
        raise ValueError(f"Unsupported cold-chain commodity '{commodity}'.")
    if not hourly_temps_c:
        raise ValueError("At least one hourly temperature reading is required.")

    base_hours = cfg["base_shelf_days"] * 24.0
    consumed_eq_hours = 0.0
    chilling_hours = 0
    heat_excursion_hours = 0
    total_resp_kwh = 0.0
    mass = max(0.1, float(lot_mass_tonnes))

    for temp in hourly_temps_c:
        t = float(temp)
        accel = cfg["q10"] ** ((t - cfg["opt_temp_c"]) / 10.0)
        consumed_eq_hours += max(0.35, accel)
        if t < cfg["chill_threshold_c"]:
            chilling_hours += 1
        if t > cfg["opt_temp_c"] + 4.0:
            heat_excursion_hours += 1
        resp_w_per_t = cfg["resp_w_per_t_at_10c"] * (cfg["q10"] ** ((t - 10.0) / 10.0))
        total_resp_kwh += (resp_w_per_t * mass) / 1000.0

    remaining_eq_hours = max(0.0, base_hours - consumed_eq_hours)
    quality_index = max(0.0, min(100.0, (remaining_eq_hours / base_hours) * 100.0 - chilling_hours * 1.5))

    return {
        "commodity": commodity,
        "hours_monitored": len(hourly_temps_c),
        "equivalent_optimal_hours_consumed": round(consumed_eq_hours, 2),
        "remaining_shelf_life_days_at_optimal": round(remaining_eq_hours / 24.0, 2),
        "quality_score_pct": round(quality_index, 2),
        "chilling_injury_hours": chilling_hours,
        "heat_excursion_hours": heat_excursion_hours,
        "respiration_cooling_load_kwh": round(total_resp_kwh, 3),
        "dispatch_priority": "urgent_fefo" if quality_index < 65.0 or chilling_hours > 4 else "normal",
    }
