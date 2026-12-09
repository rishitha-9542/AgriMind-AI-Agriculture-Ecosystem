"""Seasonal Mandi agricultural commodity price forecaster and basis-risk analyzer."""

from __future__ import annotations

import math
from statistics import mean, stdev
from typing import Sequence


def holt_linear_forecast(
    prices: Sequence[float],
    horizon: int = 7,
    alpha: float = 0.42,
    beta: float = 0.18,
) -> dict:
    """Compute Holt double-exponential smoothing trend forecast with 80% and 95% bands."""
    series = [float(p) for p in prices if p is not None and float(p) > 0]
    if len(series) < 4:
        raise ValueError("At least 4 historical positive price points are required.")

    h = max(1, min(30, int(horizon)))
    a = max(0.05, min(0.95, float(alpha)))
    b = max(0.01, min(0.80, float(beta)))

    level = series[0]
    trend = (series[-1] - series[0]) / max(1, len(series) - 1)
    fitted = []
    residuals = []

    for y in series:
        pred = level + trend
        fitted.append(pred)
        residuals.append(y - pred)
        next_level = a * y + (1.0 - a) * (level + trend)
        next_trend = b * (next_level - level) + (1.0 - b) * trend
        level, trend = next_level, next_trend

    rmse = math.sqrt(sum(r * r for r in residuals) / len(residuals))
    last_price = series[-1]

    forecast_points = []
    for step in range(1, h + 1):
        pt = max(1.0, level + step * trend)
        se = rmse * math.sqrt(1.0 + 0.12 * (step - 1))
        forecast_points.append({
            "step": step,
            "point_forecast": round(pt, 2),
            "ci_80_low": round(max(1.0, pt - 1.2816 * se), 2),
            "ci_80_high": round(pt + 1.2816 * se, 2),
            "ci_95_low": round(max(1.0, pt - 1.96 * se), 2),
            "ci_95_high": round(pt + 1.96 * se, 2),
        })

    horizon_end = forecast_points[-1]["point_forecast"]
    expected_change_pct = ((horizon_end - last_price) / last_price) * 100.0
    cv_pct = (stdev(series) / mean(series)) * 100.0 if len(series) > 1 else 0.0

    if expected_change_pct >= 4.0:
        signal = "hold_inventory_bullish"
    elif expected_change_pct <= -4.0:
        signal = "lock_forward_contract_bearish"
    else:
        signal = "neutral_stagger_sales"

    return {
        "observations": len(series),
        "latest_price": round(last_price, 2),
        "smoothed_level": round(level, 2),
        "daily_trend": round(trend, 3),
        "rmse": round(rmse, 2),
        "historical_cv_pct": round(cv_pct, 2),
        "expected_change_pct": round(expected_change_pct, 2),
        "marketing_signal": signal,
        "forecast": forecast_points,
    }


def analyze_mandi_basis_arbitrage(
    local_mandi_price_quintal: float,
    terminal_mandi_price_quintal: float,
    transport_cost_per_quintal: float,
    loading_mandi_fee_pct: float = 2.5,
) -> dict:
    """Evaluate net spatial arbitrage spread between local APMC mandi and terminal market."""
    local_p = max(1.0, float(local_mandi_price_quintal))
    term_p = max(1.0, float(terminal_mandi_price_quintal))
    freight = max(0.0, float(transport_cost_per_quintal))
    fee = term_p * (max(0.0, float(loading_mandi_fee_pct)) / 100.0)

    net_terminal = term_p - freight - fee
    spread = net_terminal - local_p
    roi_pct = (spread / local_p) * 100.0
    return {
        "local_price_inr_qtl": round(local_p, 2),
        "terminal_gross_inr_qtl": round(term_p, 2),
        "freight_and_fees_inr_qtl": round(freight + fee, 2),
        "net_terminal_realization_inr_qtl": round(net_terminal, 2),
        "arbitrage_spread_inr_qtl": round(spread, 2),
        "arbitrage_gain_pct": round(roi_pct, 2),
        "recommended_market": "terminal_mandi" if spread > 75.0 else "local_mandi",
    }
