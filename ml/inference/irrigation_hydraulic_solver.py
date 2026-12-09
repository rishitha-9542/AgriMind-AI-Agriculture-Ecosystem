"""Drip & sprinkler irrigation hydraulic friction loss, emitter uniformity, and pump sizing solver."""

from __future__ import annotations

import math
from statistics import mean
from typing import Sequence


def hazen_williams_head_loss_m(
    flow_lps: float,
    pipe_inner_diameter_mm: float,
    length_m: float,
    c_factor: float = 150.0,
    outlet_reduction_f: float = 1.0,
) -> float:
    """Compute pipe friction head loss (meters) via Hazen-Williams + Christiansen multiple-outlet factor."""
    q_m3_s = max(0.0, float(flow_lps)) / 1000.0
    if q_m3_s == 0.0:
        return 0.0
    d_m = max(0.006, float(pipe_inner_diameter_mm) / 1000.0)
    l_m = max(0.0, float(length_m))
    c = max(60.0, float(c_factor))
    f = max(0.30, min(1.0, float(outlet_reduction_f)))

    hf = 10.67 * l_m * ((q_m3_s / c) ** 1.852) * (d_m ** -4.8704) * f
    return round(hf, 4)


def christiansen_f_factor(num_outlets: int, m_exponent: float = 1.852) -> float:
    """Compute Christiansen multiple-outlet friction reduction factor F."""
    n = max(1, int(num_outlets))
    if n == 1:
        return 1.0
    f = (1.0 / (m_exponent + 1.0)) + (1.0 / (2.0 * n)) + (math.sqrt(m_exponent - 1.0) / (6.0 * (n ** 2)))
    return round(min(1.0, f), 4)


def evaluate_emitter_uniformity(emitter_flows_lph: Sequence[float]) -> dict:
    """Compute Emission Uniformity (EU%) and Christiansen Uniformity Coefficient (CU%)."""
    flows = [max(0.0, float(v)) for v in emitter_flows_lph]
    if len(flows) < 4:
        raise ValueError("At least 4 emitter catch-can measurements are required.")

    avg_q = mean(flows)
    if avg_q <= 0.0:
        raise ValueError("Mean emitter flow must be positive.")

    sorted_q = sorted(flows)
    low_q_count = max(1, len(sorted_q) // 4)
    low_quarter_avg = mean(sorted_q[:low_q_count])

    eu_pct = (low_quarter_avg / avg_q) * 100.0
    abs_dev_sum = sum(abs(q - avg_q) for q in flows)
    cu_pct = (1.0 - (abs_dev_sum / (len(flows) * avg_q))) * 100.0

    if eu_pct >= 90.0:
        grade = "excellent"
    elif eu_pct >= 80.0:
        grade = "good"
    elif eu_pct >= 70.0:
        grade = "fair_flush_laterals"
    else:
        grade = "poor_clogging_remediate"

    return {
        "samples": len(flows),
        "mean_flow_lph": round(avg_q, 3),
        "low_quarter_mean_lph": round(low_quarter_avg, 3),
        "emission_uniformity_pct": round(eu_pct, 2),
        "christiansen_uniformity_pct": round(cu_pct, 2),
        "uniformity_grade": grade,
    }


def size_irrigation_pump(
    total_flow_lps: float,
    static_lift_m: float,
    operating_pressure_bar: float,
    mainline_diameter_mm: float,
    mainline_length_m: float,
    lateral_diameter_mm: float = 16.0,
    lateral_length_m: float = 60.0,
    emitters_per_lateral: int = 100,
    emitter_flow_lph: float = 4.0,
    pump_efficiency: float = 0.68,
    motor_efficiency: float = 0.88,
) -> dict:
    """Compute Total Dynamic Head (TDH) and required electrical shaft/input kW."""
    f_lat = christiansen_f_factor(emitters_per_lateral)
    lat_q_lps = (emitters_per_lateral * emitter_flow_lph) / 3600.0
    hf_lateral = hazen_williams_head_loss_m(lat_q_lps, lateral_diameter_mm, lateral_length_m, 145.0, f_lat)
    hf_main = hazen_williams_head_loss_m(total_flow_lps, mainline_diameter_mm, mainline_length_m, 150.0, 1.0)
    minor_losses_m = round(0.10 * (hf_main + hf_lateral) + 2.5, 3)  # filter + valves

    emitter_head_m = max(1.0, float(operating_pressure_bar) * 10.197)
    tdh_m = max(1.0, float(static_lift_m)) + emitter_head_m + hf_main + hf_lateral + minor_losses_m

    hydraulic_kw = (9.81 * max(0.1, float(total_flow_lps)) * tdh_m) / 1000.0
    overall_eff = max(0.25, min(0.92, float(pump_efficiency) * float(motor_efficiency)))
    input_kw = hydraulic_kw / overall_eff

    return {
        "total_flow_lps": round(float(total_flow_lps), 3),
        "static_lift_m": round(float(static_lift_m), 2),
        "operating_head_m": round(emitter_head_m, 2),
        "mainline_friction_loss_m": hf_main,
        "lateral_friction_loss_m": hf_lateral,
        "filter_and_fitting_loss_m": minor_losses_m,
        "total_dynamic_head_m": round(tdh_m, 2),
        "hydraulic_power_kw": round(hydraulic_kw, 3),
        "required_motor_input_kw": round(input_kw, 3),
        "recommended_motor_hp": round((input_kw / 0.7457) * 1.15, 2),
    }
