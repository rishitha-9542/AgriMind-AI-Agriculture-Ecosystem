"""Multi-nutrient crop uptake, pH availability curve, and least-cost fertilizer blend solver."""

from __future__ import annotations

from dataclasses import dataclass

# Nutrient removal + target soil buildup per tonne of grain/produce (kg/tonne)
CROP_UPTAKE_KG_PER_TONNE: dict[str, dict[str, float]] = {
    "rice": {"N": 22.0, "P2O5": 11.0, "K2O": 28.0, "S": 3.5, "Zn": 0.08},
    "wheat": {"N": 25.0, "P2O5": 10.5, "K2O": 24.0, "S": 4.0, "Zn": 0.07},
    "maize": {"N": 24.0, "P2O5": 12.0, "K2O": 26.0, "S": 3.8, "Zn": 0.10},
    "cotton": {"N": 42.0, "P2O5": 18.0, "K2O": 45.0, "S": 6.5, "Zn": 0.12},
    "sugarcane": {"N": 1.9, "P2O5": 0.9, "K2O": 2.6, "S": 0.35, "Zn": 0.01},
    "potato": {"N": 5.5, "P2O5": 2.4, "K2O": 8.0, "S": 0.7, "Zn": 0.02},
    "tomato": {"N": 3.2, "P2O5": 1.3, "K2O": 4.8, "S": 0.5, "Zn": 0.015},
    "soybean": {"N": 32.0, "P2O5": 16.0, "K2O": 36.0, "S": 7.5, "Zn": 0.09},
    "groundnut": {"N": 35.0, "P2O5": 14.0, "K2O": 28.0, "S": 8.0, "Zn": 0.08},
}

# Standard commercial fertilizer grades (% nutrient by weight & benchmark INR/kg)
FERTILIZER_PRODUCTS: list[dict] = [
    {"code": "UREA", "name": "Neem-Coated Urea (46-0-0)", "N": 0.46, "P2O5": 0.0, "K2O": 0.0, "S": 0.0, "Zn": 0.0, "price_inr_kg": 6.2},
    {"code": "DAP", "name": "Di-Ammonium Phosphate (18-46-0)", "N": 0.18, "P2O5": 0.46, "K2O": 0.0, "S": 0.0, "Zn": 0.0, "price_inr_kg": 27.0},
    {"code": "MOP", "name": "Muriate of Potash (0-0-60)", "N": 0.0, "P2O5": 0.0, "K2O": 0.60, "S": 0.0, "Zn": 0.0, "price_inr_kg": 34.0},
    {"code": "SSP", "name": "Single Super Phosphate (0-16-0-11S)", "N": 0.0, "P2O5": 0.16, "K2O": 0.0, "S": 0.11, "Zn": 0.0, "price_inr_kg": 11.5},
    {"code": "BENTONITE_S", "name": "Bentonite Sulphur (90% S)", "N": 0.0, "P2O5": 0.0, "K2O": 0.0, "S": 0.90, "Zn": 0.0, "price_inr_kg": 42.0},
    {"code": "ZINC_SULFATE", "name": "Zinc Sulphate Heptahydrate (21% Zn, 10% S)", "N": 0.0, "P2O5": 0.0, "K2O": 0.0, "S": 0.10, "Zn": 0.21, "price_inr_kg": 95.0},
]


@dataclass(frozen=True)
class SoilNutrientState:
    """Measured available soil nutrient status (kg/ha) and pH."""

    available_n_kg_ha: float
    available_p_kg_ha: float
    available_k_kg_ha: float
    available_s_kg_ha: float = 18.0
    available_zn_ppm: float = 0.8
    ph: float = 6.8
    organic_carbon_pct: float = 0.65


def ph_availability_factor(ph: float) -> dict[str, float]:
    """Estimate nutrient bioavailability multipliers across soil pH 4.0..9.5."""
    p = max(4.0, min(9.5, float(ph)))
    n_eff = 0.82 if 6.0 <= p <= 7.8 else max(0.55, 0.82 - 0.10 * abs(p - 6.8))
    p_eff = 0.68 if 6.2 <= p <= 7.3 else max(0.32, 0.68 - 0.18 * abs(p - 6.75))
    k_eff = 0.85 if p >= 6.0 else max(0.60, 0.85 - 0.12 * (6.0 - p))
    zn_eff = 0.75 if p <= 7.2 else max(0.30, 0.75 - 0.22 * (p - 7.2))
    return {
        "N": round(n_eff, 3),
        "P2O5": round(p_eff, 3),
        "K2O": round(k_eff, 3),
        "Zn": round(zn_eff, 3),
        "S": 0.80,
    }


def compute_nutrient_deficit(
    crop_name: str,
    target_yield_t_ha: float,
    soil: SoilNutrientState,
    area_ha: float = 1.0,
) -> dict:
    """Calculate crop nutrient demand, soil credit, pH lockup adjustment, and net deficit."""
    crop_key = crop_name.strip().lower()
    uptake = CROP_UPTAKE_KG_PER_TONNE.get(crop_key, CROP_UPTAKE_KG_PER_TONNE["wheat"])
    yield_t = max(0.5, float(target_yield_t_ha))
    area = max(0.05, float(area_ha))
    avail_mult = ph_availability_factor(soil.ph)

    # Mineralization bonus from soil organic carbon (kg N/ha per season)
    oc_n_credit = max(0.0, (float(soil.organic_carbon_pct) - 0.4) * 28.0)

    demand_n = uptake["N"] * yield_t
    demand_p = uptake["P2O5"] * yield_t
    demand_k = uptake["K2O"] * yield_t
    demand_s = uptake["S"] * yield_t
    demand_zn = uptake["Zn"] * yield_t

    # Effective soil contribution (conservative agronomic recovery fractions)
    credit_n = max(0.0, float(soil.available_n_kg_ha) * 0.32 + oc_n_credit)
    credit_p = max(0.0, float(soil.available_p_kg_ha) * 2.29 * 0.45)  # P -> P2O5
    credit_k = max(0.0, float(soil.available_k_kg_ha) * 1.205 * 0.45)  # K -> K2O
    credit_s = max(0.0, float(soil.available_s_kg_ha) * 0.50)
    credit_zn = max(0.0, float(soil.available_zn_ppm) * 0.60)

    req_n_ha = max(0.0, (demand_n - credit_n) / avail_mult["N"])
    req_p_ha = max(0.0, (demand_p - credit_p) / avail_mult["P2O5"])
    req_k_ha = max(0.0, (demand_k - credit_k) / avail_mult["K2O"])
    req_s_ha = max(0.0, (demand_s - credit_s) / avail_mult["S"])
    req_zn_ha = max(0.0, (demand_zn - credit_zn) / avail_mult["Zn"])

    return {
        "crop": crop_name,
        "area_ha": round(area, 3),
        "target_yield_t_ha": round(yield_t, 2),
        "ph_availability": avail_mult,
        "per_ha_deficit_kg": {
            "N": round(req_n_ha, 2),
            "P2O5": round(req_p_ha, 2),
            "K2O": round(req_k_ha, 2),
            "S": round(req_s_ha, 2),
            "Zn": round(req_zn_ha, 3),
        },
        "total_field_deficit_kg": {
            "N": round(req_n_ha * area, 2),
            "P2O5": round(req_p_ha * area, 2),
            "K2O": round(req_k_ha * area, 2),
            "S": round(req_s_ha * area, 2),
            "Zn": round(req_zn_ha * area, 3),
        },
    }


def solve_fertilizer_blend(deficit_kg: dict[str, float]) -> dict:
    """Solve a practical, cost-aware commercial fertilizer blend & 3-stage split schedule."""
    need_n = max(0.0, float(deficit_kg.get("N", 0.0)))
    need_p = max(0.0, float(deficit_kg.get("P2O5", 0.0)))
    need_k = max(0.0, float(deficit_kg.get("K2O", 0.0)))
    need_s = max(0.0, float(deficit_kg.get("S", 0.0)))
    need_zn = max(0.0, float(deficit_kg.get("Zn", 0.0)))

    # 1. Supply Zn via Zinc Sulfate (also contributes 10% S)
    zn_sulfate_kg = round(need_zn / 0.21, 2) if need_zn > 0 else 0.0
    supplied_s = zn_sulfate_kg * 0.10

    # 2. Choose between DAP vs SSP+Urea for P2O5 depending on whether S is also needed
    rem_s = max(0.0, need_s - supplied_s)
    dap_kg = 0.0
    ssp_kg = 0.0
    if need_p > 0:
        if rem_s > 6.0:
            # Use SSP to co-supply P2O5 and S up to S requirement, then DAP for remaining P
            ssp_for_s = rem_s / 0.11
            ssp_max_for_p = need_p / 0.16
            ssp_kg = round(min(ssp_for_s, ssp_max_for_p), 2)
            rem_p = max(0.0, need_p - ssp_kg * 0.16)
            dap_kg = round(rem_p / 0.46, 2) if rem_p > 0 else 0.0
        else:
            dap_kg = round(need_p / 0.46, 2)

    supplied_s += ssp_kg * 0.11
    rem_s = max(0.0, need_s - supplied_s)
    bentonite_s_kg = round(rem_s / 0.90, 2) if rem_s > 0.5 else 0.0

    # 3. Remaining N after DAP -> Urea
    n_from_dap = dap_kg * 0.18
    rem_n = max(0.0, need_n - n_from_dap)
    urea_kg = round(rem_n / 0.46, 2) if rem_n > 0 else 0.0

    # 4. K2O -> MOP
    mop_kg = round(need_k / 0.60, 2) if need_k > 0 else 0.0

    quantities = {
        "UREA": urea_kg,
        "DAP": dap_kg,
        "MOP": mop_kg,
        "SSP": ssp_kg,
        "BENTONITE_S": bentonite_s_kg,
        "ZINC_SULFATE": zn_sulfate_kg,
    }

    line_items = []
    total_cost_inr = 0.0
    total_kg = 0.0
    for prod in FERTILIZER_PRODUCTS:
        qty = quantities[prod["code"]]
        if qty <= 0.0:
            continue
        cost = round(qty * prod["price_inr_kg"], 2)
        total_cost_inr += cost
        total_kg += qty
        line_items.append({
            "code": prod["code"],
            "name": prod["name"],
            "quantity_kg": qty,
            "bags_50kg": round(qty / 50.0, 2),
            "estimated_cost_inr": cost,
        })

    split_schedule = [
        {
            "stage": "Basal (At Sowing)",
            "UREA_kg": round(urea_kg * 0.35, 2),
            "DAP_kg": dap_kg,
            "SSP_kg": ssp_kg,
            "MOP_kg": round(mop_kg * 0.50, 2),
            "ZINC_SULFATE_kg": zn_sulfate_kg,
            "BENTONITE_S_kg": bentonite_s_kg,
        },
        {
            "stage": "Top Dressing 1 (Active Vegetative, ~25 DAS)",
            "UREA_kg": round(urea_kg * 0.35, 2),
            "MOP_kg": round(mop_kg * 0.25, 2),
        },
        {
            "stage": "Top Dressing 2 (Panicle/Flowering Initiation, ~50 DAS)",
            "UREA_kg": round(urea_kg * 0.30, 2),
            "MOP_kg": round(mop_kg * 0.25, 2),
        },
    ]

    return {
        "line_items": line_items,
        "total_product_kg": round(total_kg, 2),
        "total_estimated_cost_inr": round(total_cost_inr, 2),
        "split_schedule": split_schedule,
    }


def optimize_field_nutrition(
    crop_name: str,
    target_yield_t_ha: float,
    soil: SoilNutrientState,
    area_ha: float = 1.0,
) -> dict:
    """End-to-end field nutrient deficit and fertilizer blend prescription."""
    deficit = compute_nutrient_deficit(crop_name, target_yield_t_ha, soil, area_ha=area_ha)
    blend = solve_fertilizer_blend(deficit["total_field_deficit_kg"])
    return {**deficit, "fertilizer_blend": blend}
