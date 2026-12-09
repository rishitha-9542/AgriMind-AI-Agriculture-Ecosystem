"""Ellis-Roberts seed viability & germination decay model under storage conditions."""

from __future__ import annotations

import math

# Species viability constants (Ke, Cw, Ch, Cq) adapted from Ellis & Roberts (1980)
SEED_SPECIES_CONSTANTS: dict[str, dict[str, float]] = {
    "wheat": {"ke": 9.983, "cw": 5.896, "ch": 0.040, "cq": 0.000428, "min_cert_germ_pct": 85.0},
    "rice": {"ke": 9.520, "cw": 5.380, "ch": 0.040, "cq": 0.000428, "min_cert_germ_pct": 80.0},
    "maize": {"ke": 8.950, "cw": 5.120, "ch": 0.040, "cq": 0.000428, "min_cert_germ_pct": 90.0},
    "soybean": {"ke": 7.748, "cw": 3.980, "ch": 0.040, "cq": 0.000428, "min_cert_germ_pct": 70.0},
    "cotton": {"ke": 8.210, "cw": 4.450, "ch": 0.040, "cq": 0.000428, "min_cert_germ_pct": 65.0},
    "groundnut": {"ke": 7.450, "cw": 3.850, "ch": 0.040, "cq": 0.000428, "min_cert_germ_pct": 70.0},
    "onion": {"ke": 6.975, "cw": 3.470, "ch": 0.040, "cq": 0.000428, "min_cert_germ_pct": 70.0},
}


def _norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _norm_ppf(p: float) -> float:
    """Acklam-free binary search inverse normal CDF for p in (0.001, 0.999)."""
    prob = max(0.001, min(0.999, float(p)))
    lo, hi = -4.0, 4.0
    for _ in range(42):
        mid = 0.5 * (lo + hi)
        if _norm_cdf(mid) < prob:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def compute_sigma_days(crop: str, moisture_pct: float, storage_temp_c: float) -> float:
    """Compute seed longevity standard deviation sigma (days) from Ellis-Roberts log10(sigma)."""
    cfg = SEED_SPECIES_CONSTANTS.get(crop.strip().lower(), SEED_SPECIES_CONSTANTS["wheat"])
    m = max(4.0, min(22.0, float(moisture_pct)))
    t = max(-5.0, min(45.0, float(storage_temp_c)))
    log10_sigma = cfg["ke"] - cfg["cw"] * math.log10(m) - cfg["ch"] * t - cfg["cq"] * (t ** 2)
    return max(1.0, 10.0 ** log10_sigma)


def predict_seed_germination(
    crop: str,
    initial_germination_pct: float,
    moisture_pct: float,
    storage_temp_c: float,
    storage_days: int,
) -> dict:
    """Predict current germination %, certification compliance, and remaining safe days."""
    key = crop.strip().lower()
    cfg = SEED_SPECIES_CONSTANTS.get(key, SEED_SPECIES_CONSTANTS["wheat"])
    init_p = max(0.05, min(0.995, float(initial_germination_pct) / 100.0))
    days = max(0, int(storage_days))

    sigma = compute_sigma_days(key, moisture_pct, storage_temp_c)
    ki = _norm_ppf(init_p)
    v_probit = ki - (days / sigma)
    current_germ = _norm_cdf(v_probit) * 100.0

    target_p = cfg["min_cert_germ_pct"] / 100.0
    target_probit = _norm_ppf(target_p)
    days_to_threshold = max(0.0, (ki - target_probit) * sigma - days)

    return {
        "crop": crop,
        "initial_germination_pct": round(init_p * 100.0, 2),
        "current_germination_pct": round(current_germ, 2),
        "certification_min_pct": cfg["min_cert_germ_pct"],
        "certified_viable": current_germ >= cfg["min_cert_germ_pct"],
        "sigma_days": round(sigma, 1),
        "remaining_certified_days": int(round(days_to_threshold)),
        "recommended_action": (
            "retest_or_discard" if current_germ < cfg["min_cert_germ_pct"]
            else ("prioritize_sowing" if days_to_threshold < 45 else "safe_storage")
        ),
    }
