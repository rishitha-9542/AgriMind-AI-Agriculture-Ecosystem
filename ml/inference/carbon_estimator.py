"""Regenerative agriculture soil carbon sequestration & GHG abatement estimator (IPCC Tier-1 calibrated)."""

from __future__ import annotations

ACRES_TO_HECTARES = 0.404686
BUFFER_POOL_RATIO = 0.15
DEFAULT_CREDIT_PRICE_INR = 1450.0

PRACTICE_FACTORS: dict[str, dict] = {
    "no_till": {
        "seq_tco2e_ha_yr": 1.35,
        "n2o_reduction_tco2e_ha_yr": 0.25,
        "soc_gain_pct_yr": 0.08,
        "label": "Conservation / Zero Tillage",
    },
    "cover_cropping": {
        "seq_tco2e_ha_yr": 1.65,
        "n2o_reduction_tco2e_ha_yr": 0.35,
        "soc_gain_pct_yr": 0.11,
        "label": "Multi-Species Legume Cover Cropping",
    },
    "biochar_application": {
        "seq_tco2e_ha_yr": 2.40,
        "n2o_reduction_tco2e_ha_yr": 0.45,
        "soc_gain_pct_yr": 0.16,
        "label": "Pyrolyzed Agri-Residue Biochar",
    },
    "compost_mulching": {
        "seq_tco2e_ha_yr": 1.25,
        "n2o_reduction_tco2e_ha_yr": 0.20,
        "soc_gain_pct_yr": 0.09,
        "label": "Enriched Compost & Residue Mulching",
    },
    "agroforestry": {
        "seq_tco2e_ha_yr": 3.10,
        "n2o_reduction_tco2e_ha_yr": 0.30,
        "soc_gain_pct_yr": 0.14,
        "label": "Bund Timber / Fruit Agroforestry",
    },
    "drip_fertigation": {
        "seq_tco2e_ha_yr": 0.70,
        "n2o_reduction_tco2e_ha_yr": 0.55,
        "soc_gain_pct_yr": 0.04,
        "label": "Precision Drip & Split N-Fertigation",
    },
}

SOIL_RETENTION_MODIFIERS: dict[str, float] = {
    "Clay": 1.15,
    "Black Cotton": 1.14,
    "Peaty": 1.12,
    "Alluvial": 1.05,
    "Loamy": 1.05,
    "Silty": 1.00,
    "Red": 0.94,
    "Sandy": 0.85,
}


def estimate_practice_impact(
    practice_type: str,
    area_acres: float,
    duration_months: int,
    *,
    soil_type: str | None = None,
    baseline_soc_pct: float | None = None,
    unit_price_inr: float = DEFAULT_CREDIT_PRICE_INR,
) -> dict:
    """Compute verified CO2e abatement, buffer pool holdback, SOC delta, and estimated INR credit value."""
    profile = PRACTICE_FACTORS.get(practice_type)
    if not profile:
        raise ValueError(f"Unsupported regenerative practice '{practice_type}'.")

    area_ha = max(0.01, float(area_acres) * ACRES_TO_HECTARES)
    years = max(1, int(duration_months)) / 12.0
    soil_mod = SOIL_RETENTION_MODIFIERS.get(soil_type or "", 1.0)
    soc_saturation_factor = 1.05 if (baseline_soc_pct is not None and baseline_soc_pct < 0.75) else 1.0

    annual_rate = (profile["seq_tco2e_ha_yr"] + profile["n2o_reduction_tco2e_ha_yr"]) * soil_mod * soc_saturation_factor
    gross_co2e = round(area_ha * annual_rate * years, 4)
    buffer_pool = round(gross_co2e * BUFFER_POOL_RATIO, 4)
    net_verified = round(gross_co2e - buffer_pool, 4)
    soc_delta = round(profile["soc_gain_pct_yr"] * soil_mod * years, 4)
    est_value_inr = round(net_verified * float(unit_price_inr), 2)

    return {
        "practice_label": profile["label"],
        "area_hectares": round(area_ha, 4),
        "duration_years": round(years, 3),
        "soil_modifier": soil_mod,
        "gross_co2e_tonnes": gross_co2e,
        "buffer_pool_tonnes": buffer_pool,
        "net_verified_tonnes": net_verified,
        "projected_soc_delta_pct": soc_delta,
        "estimated_value_inr": est_value_inr,
    }


def compute_regenerative_scorecard(practices: list[dict], latest_soc_pct: float | None = None) -> dict:
    """Summarize regenerative diversity, net sequestration, and practice gaps for a farm."""
    distinct_practices = sorted({p["practice_type"] for p in practices})
    total_gross = round(sum(float(p.get("gross_co2e_tonnes", 0)) for p in practices), 3)
    total_net = round(sum(float(p.get("net_verified_tonnes", 0)) for p in practices), 3)
    verified_count = sum(1 for p in practices if p.get("verification_status") in ("field_verified", "credited"))

    diversity_pts = min(40, len(distinct_practices) * 10)
    volume_pts = min(35, round(total_net * 2.5, 1))
    soc_pts = 15 if (latest_soc_pct is not None and latest_soc_pct >= 0.75) else (8 if latest_soc_pct is not None else 5)
    verification_pts = 10 if verified_count > 0 else 0
    score = round(min(100.0, diversity_pts + volume_pts + soc_pts + verification_pts), 1)

    if score >= 80:
        grade = "Pioneer"
    elif score >= 60:
        grade = "Steward"
    elif score >= 35:
        grade = "Transitioning"
    else:
        grade = "Baseline"

    missing = [ptype for ptype in PRACTICE_FACTORS if ptype not in distinct_practices]
    recommendations = [
        {"practice_type": m, "label": PRACTICE_FACTORS[m]["label"], "annual_tco2e_ha": PRACTICE_FACTORS[m]["seq_tco2e_ha_yr"]}
        for m in missing[:3]
    ]

    return {
        "regenerative_score": score,
        "grade": grade,
        "practice_diversity_count": len(distinct_practices),
        "verified_practices_count": verified_count,
        "gross_co2e_tonnes": total_gross,
        "net_verified_tonnes": total_net,
        "latest_soc_pct": latest_soc_pct,
        "recommended_next_practices": recommendations,
    }
