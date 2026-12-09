"""Unit tests for MRL, PHI & FRAC/IRAC Rotation Matrix."""

from ml.inference.pesticide_mrl_rotation_matrix import CROP_PROTECTION_MATRIX, evaluate_spray_safety


def test_phi_and_resistance_rotation_validation():
    assert len(CROP_PROTECTION_MATRIX) >= 22
    bad = evaluate_spray_safety(
        molecule_code="IMIDACLOPRID",
        spray_date_iso="2026-12-01",
        planned_harvest_iso="2026-12-10",
        previous_moa_group="IRAC-4A (Neonicotinoid)",
    )
    assert bad["phi_compliant"] is False
    assert bad["rotation_compliant"] is False
    assert len(bad["warnings"]) >= 2

    bio = evaluate_spray_safety(
        molecule_code="TRICHODERMA",
        spray_date_iso="2026-12-10",
        planned_harvest_iso="2026-12-10",
    )
    assert bio["phi_compliant"] is True
    assert bio["warnings"] == []
