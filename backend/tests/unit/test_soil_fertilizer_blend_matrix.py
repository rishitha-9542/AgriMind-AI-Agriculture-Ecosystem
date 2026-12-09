"""Unit tests for Soil Order & Fertilizer Grade Blend Optimizer."""

from ml.inference.soil_series_fertilizer_matrix import (
    FERTILIZER_GRADE_MATRIX,
    SOIL_ORDER_PROFILES,
    compute_npk_bag_blend,
)


def test_npk_blend_credits_dap_nitrogen_correctly():
    assert len(FERTILIZER_GRADE_MATRIX) >= 28
    assert len(SOIL_ORDER_PROFILES) >= 8
    res = compute_npk_bag_blend(target_n_kg=120, target_p2o5_kg=60, target_k2o_kg=40, prefer_ssp=False)
    assert abs(res["phosphate_kg"] - 130.43) < 0.5
    assert abs(res["urea_kg"] - 209.83) < 0.5
    assert res["estimated_fertilizer_cost_inr"] > 0
