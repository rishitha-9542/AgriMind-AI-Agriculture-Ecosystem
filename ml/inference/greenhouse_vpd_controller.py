"""Greenhouse psychrometric VPD, enthalpy, condensation & climate actuator controller."""

from __future__ import annotations

import math


def compute_greenhouse_psychrometrics(temp_c: float, rh_pct: float) -> dict:
    """Compute SVP, AVP, VPD (kPa), absolute humidity (g/m3), enthalpy (kJ/kg), and dew point."""
    t = float(temp_c)
    rh = max(5.0, min(100.0, float(rh_pct)))
    svp = 0.6108 * math.exp((17.27 * t) / (t + 237.3))
    avp = svp * (rh / 100.0)
    vpd = max(0.0, svp - avp)

    # Humidity ratio W (kg water / kg dry air) at sea-level 101.325 kPa
    w_ratio = 0.62198 * avp / max(1.0, 101.325 - avp)
    enthalpy = 1.006 * t + w_ratio * (2501.0 + 1.86 * t)
    abs_humidity_g_m3 = (avp * 1000.0 * 2.1674) / (t + 273.15)

    alpha = math.log(rh / 100.0) + (17.625 * t) / (243.04 + t)
    dew_point = (243.04 * alpha) / (17.625 - alpha)

    return {
        "temp_c": round(t, 2),
        "rh_pct": round(rh, 2),
        "svp_kpa": round(svp, 4),
        "vpd_kpa": round(vpd, 4),
        "dew_point_c": round(dew_point, 2),
        "enthalpy_kj_kg": round(enthalpy, 2),
        "absolute_humidity_g_m3": round(abs_humidity_g_m3, 2),
    }


def recommend_greenhouse_actuators(
    inside_temp_c: float,
    inside_rh_pct: float,
    crop_stage: str = "vegetative",
    solar_wm2: float = 550.0,
) -> dict:
    """Generate greenhouse fan-pad, roof vent, fogging, and shade-screen setpoints."""
    psy = compute_greenhouse_psychrometrics(inside_temp_c, inside_rh_pct)
    vpd = psy["vpd_kpa"]
    targets = {
        "propagation": (0.4, 0.8),
        "vegetative": (0.8, 1.2),
        "flowering_fruiting": (1.0, 1.5),
    }
    lo, hi = targets.get(crop_stage, (0.8, 1.2))

    actions = []
    if vpd > hi or inside_temp_c > 31.0:
        actions.append("activate_evaporative_pad_and_exhaust_fans")
        actions.append("pulse_high_pressure_fogger")
    elif vpd < lo or inside_rh_pct > 86.0:
        actions.append("open_roof_vents_dehumidify")
        actions.append("enable_horizontal_airflow_fans_anti_botrytis")
    else:
        actions.append("hold_optimal_vpd_band")

    if solar_wm2 > 750.0:
        actions.append("deploy_50pct_aluminet_shade_screen")

    return {
        "psychrometrics": psy,
        "crop_stage": crop_stage,
        "target_vpd_band_kpa": [lo, hi],
        "vpd_status": "too_dry_high_vpd" if vpd > hi else ("too_humid_condensation_risk" if vpd < lo else "optimal"),
        "actuator_commands": actions,
    }
