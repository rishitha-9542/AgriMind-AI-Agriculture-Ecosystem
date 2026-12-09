"""Soil salinity, Sodium Adsorption Ratio (SAR), leaching fraction, and gypsum reclamation solver."""

from __future__ import annotations

import math


def compute_sar(na_meq_l: float, ca_meq_l: float, mg_meq_l: float) -> float:
    """Compute Sodium Adsorption Ratio: Na / sqrt((Ca + Mg) / 2)."""
    na = max(0.0, float(na_meq_l))
    divalent = max(0.05, float(ca_meq_l) + float(mg_meq_l))
    return round(na / math.sqrt(divalent / 2.0), 3)


def estimate_esp_from_sar(sar: float) -> float:
    """Estimate Exchangeable Sodium Percentage (ESP%) using USDA Richards empirical formula."""
    s = max(0.0, float(sar))
    num = 100.0 * (-0.0126 + 0.01475 * s)
    den = 1.0 + (-0.0126 + 0.01475 * s)
    return round(max(0.0, min(100.0, num / den)), 2)


def compute_leaching_requirement(ec_water_ds_m: float, crop_ec_threshold_ds_m: float) -> dict:
    """Compute FAO-29 leaching fraction LR = ECw / (5 * ECe - ECw)."""
    ecw = max(0.0, float(ec_water_ds_m))
    ece = max(0.4, float(crop_ec_threshold_ds_m))
    denom = 5.0 * ece - ecw
    if denom <= 0.1:
        lr = 0.50
        feasible = False
    else:
        lr = max(0.0, min(0.50, ecw / denom))
        feasible = True
    return {
        "ec_water_ds_m": round(ecw, 3),
        "crop_ec_threshold_ds_m": round(ece, 3),
        "leaching_fraction": round(lr, 4),
        "leaching_pct": round(lr * 100.0, 2),
        "gross_water_multiplier": round(1.0 / max(0.5, 1.0 - lr), 4),
        "feasible_with_standard_drainage": feasible,
    }


def assess_soil_salinity_and_gypsum(
    ec_soil_ds_m: float,
    na_meq_l: float,
    ca_meq_l: float,
    mg_meq_l: float,
    cec_meq_100g: float = 18.0,
    bulk_density_g_cm3: float = 1.35,
    reclamation_depth_m: float = 0.30,
    target_esp_pct: float = 10.0,
    ec_water_ds_m: float = 0.8,
    crop_ec_threshold_ds_m: float = 3.0,
) -> dict:
    """Classify salinity/sodicity hazard and compute gypsum (CaSO4.2H2O) requirement in tonnes/ha."""
    sar = compute_sar(na_meq_l, ca_meq_l, mg_meq_l)
    esp = estimate_esp_from_sar(sar)
    ec = max(0.0, float(ec_soil_ds_m))

    if ec < 4.0 and esp < 15.0:
        hazard_class = "normal"
    elif ec >= 4.0 and esp < 15.0:
        hazard_class = "saline"
    elif ec < 4.0 and esp >= 15.0:
        hazard_class = "sodic"
    else:
        hazard_class = "saline_sodic"

    # Gypsum equivalent: 1 meq Na/100g soil over 0.15m ~ 1.72 t/ha pure gypsum (scaled by depth & BD)
    excess_esp = max(0.0, esp - float(target_esp_pct))
    exchangeable_na_meq = (excess_esp / 100.0) * max(1.0, float(cec_meq_100g))
    soil_mass_tonnes_ha = max(0.05, float(reclamation_depth_m)) * float(bulk_density_g_cm3) * 10000.0
    # 1 meq CaSO4.2H2O = 86 mg = 0.086 g/kg => 0.00086 kg/kg soil * 10 = 0.86 kg per 100g factor
    gypsum_pure_t_ha = exchangeable_na_meq * soil_mass_tonnes_ha * 0.00086
    gypsum_agri_75pct_t_ha = gypsum_pure_t_ha / 0.75

    leaching = compute_leaching_requirement(ec_water_ds_m, crop_ec_threshold_ds_m)

    return {
        "ec_soil_ds_m": round(ec, 3),
        "sar": sar,
        "estimated_esp_pct": esp,
        "hazard_class": hazard_class,
        "gypsum_pure_tonnes_ha": round(gypsum_pure_t_ha, 3),
        "gypsum_commercial_75pct_tonnes_ha": round(gypsum_agri_75pct_t_ha, 3),
        "leaching_requirement": leaching,
    }
