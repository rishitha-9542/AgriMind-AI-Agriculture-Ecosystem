"""Randomized Complete Block Design (RCBD) One-Way/Block ANOVA & LSD Trial Engine."""

from __future__ import annotations

import math
from statistics import mean, stdev
from typing import Sequence

# Approximate two-tailed Student t critical values at alpha=0.05 by error df
T_CRIT_95 = {
    1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306,
    9: 2.262, 10: 2.228, 12: 2.179, 15: 2.131, 20: 2.086, 24: 2.064, 30: 2.042, 60: 2.000,
}


def _t_critical_05(df_error: int) -> float:
    if df_error <= 1:
        return 12.706
    if df_error in T_CRIT_95:
        return T_CRIT_95[df_error]
    keys = sorted(T_CRIT_95)
    for idx in range(len(keys) - 1):
        if keys[idx] < df_error < keys[idx + 1]:
            lo, hi = keys[idx], keys[idx + 1]
            frac = (df_error - lo) / (hi - lo)
            return T_CRIT_95[lo] + frac * (T_CRIT_95[hi] - T_CRIT_95[lo])
    return 1.96


def compute_rcbd_anova(observations: Sequence[dict]) -> dict:
    """Run RCBD ANOVA over [{'treatment': str, 'block': int|str, 'yield_value': float}]."""
    if len(observations) < 4:
        raise ValueError("At least 4 plot trial observations are required for ANOVA.")

    treatments = sorted({str(o["treatment"]) for o in observations})
    blocks = sorted({str(o["block"]) for o in observations})
    t_count = len(treatments)
    b_count = len(blocks)
    if t_count < 2:
        raise ValueError("At least 2 distinct treatments/varieties are required.")

    all_vals = [float(o["yield_value"]) for o in observations]
    n_total = len(all_vals)
    grand_mean = mean(all_vals)
    cf = (sum(all_vals) ** 2) / n_total

    ss_total = sum((y - grand_mean) ** 2 for y in all_vals)

    by_treat: dict[str, list[float]] = {t: [] for t in treatments}
    by_block: dict[str, list[float]] = {b: [] for b in blocks}
    for o in observations:
        by_treat[str(o["treatment"])].append(float(o["yield_value"]))
        by_block[str(o["block"])].append(float(o["yield_value"]))

    ss_treat = sum(((sum(vals) ** 2) / len(vals)) for vals in by_treat.values()) - cf
    ss_block = (sum(((sum(vals) ** 2) / len(vals)) for vals in by_block.values()) - cf) if b_count > 1 else 0.0
    ss_error = max(1e-9, ss_total - ss_treat - ss_block)

    df_treat = t_count - 1
    df_block = max(0, b_count - 1)
    df_error = max(1, n_total - 1 - df_treat - df_block)

    ms_treat = ss_treat / df_treat
    ms_error = ss_error / df_error
    f_stat = ms_treat / max(1e-9, ms_error)
    cv_pct = (math.sqrt(ms_error) / max(1e-6, grand_mean)) * 100.0

    avg_reps = n_total / t_count
    se_diff = math.sqrt((2.0 * ms_error) / max(1.0, avg_reps))
    lsd_05 = _t_critical_05(df_error) * se_diff

    ranked = []
    for t in treatments:
        vals = by_treat[t]
        t_mean = mean(vals)
        t_sd = stdev(vals) if len(vals) > 1 else 0.0
        ranked.append({
            "treatment": t,
            "replications": len(vals),
            "mean_yield": round(t_mean, 3),
            "std_dev": round(t_sd, 3),
            "gain_over_grand_mean_pct": round(((t_mean - grand_mean) / max(1e-6, grand_mean)) * 100.0, 2),
        })
    ranked.sort(key=lambda r: -r["mean_yield"])
    top_mean = ranked[0]["mean_yield"]
    for item in ranked:
        item["statistically_comparable_to_best"] = (top_mean - item["mean_yield"]) <= lsd_05

    return {
        "n_observations": n_total,
        "treatments_count": t_count,
        "blocks_count": b_count,
        "grand_mean": round(grand_mean, 3),
        "ss_treatment": round(ss_treat, 4),
        "ss_block": round(ss_block, 4),
        "ss_error": round(ss_error, 4),
        "ms_error": round(ms_error, 4),
        "f_statistic": round(f_stat, 3),
        "statistically_significant_p05": f_stat >= 3.2,
        "cv_pct": round(cv_pct, 2),
        "lsd_05": round(lsd_05, 3),
        "winning_treatment": ranked[0]["treatment"],
        "treatment_rankings": ranked,
    }
