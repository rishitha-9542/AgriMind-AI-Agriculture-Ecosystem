"""Unit tests for pest GDD lifecycle and Smith-period blight risk."""

import pytest

from ml.inference.pest_gdd_lifecycle import (
    evaluate_smith_period_blight_risk,
    simulate_pest_lifecycle,
)


def test_fall_armyworm_lifecycle_reaches_early_instar_window():
    temps = [{"t_min_c": 18.0, "t_max_c": 31.0} for _ in range(5)]
    res = simulate_pest_lifecycle("fall_armyworm", temps)
    assert res["cumulative_gdd"] > 50.0
    assert res["current_stage"] == "early_instar_vulnerable"
    assert res["action_urgency"] == "high"


def test_unsupported_pest_raises_value_error():
    with pytest.raises(ValueError):
        simulate_pest_lifecycle("unknown_beetle", [{"t_min_c": 15.0, "t_max_c": 25.0}])


def test_smith_period_detects_two_consecutive_wet_warm_days():
    periods = [
        {"t_min_c": 12.0, "hours_rh_ge_88": 13.0},
        {"t_min_c": 11.5, "hours_rh_ge_88": 12.0},
        {"t_min_c": 14.0, "hours_rh_ge_88": 4.0},
    ]
    out = evaluate_smith_period_blight_risk(periods)
    assert out["full_smith_periods"] == 1
    assert out["blight_risk_level"] == "critical"
