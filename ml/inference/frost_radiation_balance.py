"""Nocturnal radiative frost risk forecaster and active frost protection sizing."""

from __future__ import annotations

import math


def dew_point_magnus(temp_c: float, rh_pct: float) -> float:
    """Compute dew point temperature (°C) using Magnus-Tetens approximation."""
    t = float(temp_c)
    rh = max(5.0, min(100.0, float(rh_pct)))
    a, b = 17.625, 243.04
    alpha = math.log(rh / 100.0) + (a * t) / (b + t)
    return round((b * alpha) / (a - alpha), 2)


def forecast_nocturnal_frost(
    sunset_temp_c: float,
    sunset_rh_pct: float,
    cloud_cover_fraction: float = 0.1,
    wind_speed_ms: float = 0.8,
    night_hours: float = 10.5,
    crop_critical_temp_c: float = 0.0,
) -> dict:
    """Predict pre-dawn minimum canopy temperature under radiative vs advective cooling."""
    t_set = float(sunset_temp_c)
    td = dew_point_magnus(t_set, sunset_rh_pct)
    clouds = max(0.0, min(1.0, float(cloud_cover_fraction)))
    wind = max(0.0, float(wind_speed_ms))
    hrs = max(4.0, min(16.0, float(night_hours)))

    # Clear-sky calm nights produce maximum radiative cooling; clouds & wind damp drop
    clear_sky_factor = 1.0 - 0.72 * (clouds ** 1.3)
    wind_mixing_factor = 1.0 / (1.0 + 0.38 * wind)
    cooling_rate_c_hr = 0.85 * clear_sky_factor * wind_mixing_factor
    raw_drop = cooling_rate_c_hr * hrs

    # Latent heat buffer slows cooling once temperature reaches dew point
    projected_min = t_set - raw_drop
    if projected_min < td:
        below_td = td - projected_min
        projected_min = td - below_td * 0.52

    margin_to_critical = projected_min - float(crop_critical_temp_c)
    if margin_to_critical <= -1.5:
        severity = "severe_freeze_emergency"
    elif margin_to_critical <= 0.5:
        severity = "frost_alert_protect"
    elif margin_to_critical <= 2.5:
        severity = "frost_watch"
    else:
        severity = "safe"

    # Under-tree micro-sprinkler latent heat rate (~3.5 mm/hr protects down to -4C)
    sprinkler_mm_hr = round(max(0.0, (float(crop_critical_temp_c) - projected_min) * 0.85 + 1.5), 2) if margin_to_critical <= 0.5 else 0.0

    return {
        "dew_point_c": td,
        "projected_min_temp_c": round(projected_min, 2),
        "crop_critical_temp_c": float(crop_critical_temp_c),
        "frost_type": "radiation_frost" if wind < 2.2 else "advection_freeze",
        "severity": severity,
        "recommended_sprinkler_rate_mm_hr": sprinkler_mm_hr,
        "activate_wind_machines": wind < 2.0 and margin_to_critical <= 1.0,
    }
