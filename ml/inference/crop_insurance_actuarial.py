"""Weather-index & historical yield burn-cost actuarial pricing for crop insurance."""

from __future__ import annotations

from statistics import mean, stdev
from typing import Sequence


def price_yield_index_policy(
    historical_yields_kg_ha: Sequence[float],
    coverage_level_pct: float = 80.0,
    sum_insured_inr_ha: float = 65000.0,
    admin_expense_loading: float = 1.18,
) -> dict:
    """Compute guaranteed threshold yield, empirical burn-cost pure premium, and VaR-95 loss."""
    yields = [max(0.0, float(y)) for y in historical_yields_kg_ha]
    if len(yields) < 5:
        raise ValueError("At least 5 historical seasons are required for actuarial pricing.")

    cov = max(50.0, min(95.0, float(coverage_level_pct))) / 100.0
    si = max(1000.0, float(sum_insured_inr_ha))
    olympic_avg = mean(sorted(yields)[1:-1]) if len(yields) >= 5 else mean(yields)
    threshold_yield = olympic_avg * cov

    loss_ratios = [max(0.0, (threshold_yield - y) / max(1.0, threshold_yield)) for y in yields]
    payouts = [lr * si for lr in loss_ratios]
    pure_premium = mean(payouts)
    pure_rate_pct = (pure_premium / si) * 100.0
    gross_premium = pure_premium * max(1.0, float(admin_expense_loading))
    sorted_payouts = sorted(payouts)
    var_95_payout = sorted_payouts[min(len(sorted_payouts) - 1, int(0.95 * len(sorted_payouts)))]

    return {
        "seasons_analyzed": len(yields),
        "olympic_average_yield_kg_ha": round(olympic_avg, 2),
        "yield_std_kg_ha": round(stdev(yields), 2),
        "threshold_yield_kg_ha": round(threshold_yield, 2),
        "pure_premium_inr_ha": round(pure_premium, 2),
        "pure_premium_rate_pct": round(pure_rate_pct, 3),
        "commercial_gross_premium_inr_ha": round(gross_premium, 2),
        "var_95_tail_payout_inr_ha": round(var_95_payout, 2),
    }
