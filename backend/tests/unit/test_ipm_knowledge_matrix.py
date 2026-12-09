"""Unit tests for 30-species IPM Knowledge Matrix & resistance rotation planner."""

from ml.inference.ipm_knowledge_matrix import (
    IPM_KNOWLEDGE_MATRIX,
    lookup_crop_ipm_protocols,
    plan_resistance_safe_spray_sequence,
)


def test_ipm_matrix_and_phi_moa_guards():
    assert len(IPM_KNOWLEDGE_MATRIX) >= 30
    tomato_pests = lookup_crop_ipm_protocols("tomato")
    assert len(tomato_pests) >= 5

    # PHI violation forces biocontrol only
    phi_block = plan_resistance_safe_spray_sequence("rice", "rice_blast", recent_moa_codes=[], days_to_harvest=5)
    assert phi_block["phi_compliant_for_chemical"] is False
    assert phi_block["recommended_tier"] == "biocontrol_and_botanical_only_phi_window"

    # MoA repeat blocked
    moa_block = plan_resistance_safe_spray_sequence("rice", "rice_blast", recent_moa_codes=["FRAC-16.1"], days_to_harvest=30)
    assert moa_block["moa_repeat_blocked"] is True
    assert moa_block["recommended_tier"] == "rotate_moa_avoid_resistance"
