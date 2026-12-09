"""Unit tests for 30-commodity grading and export MRL regulatory catalog."""

from agrimind.services.commodity_standards_catalog import (
    COMMODITY_STANDARDS_CATALOG,
    evaluate_export_mrl_against_standard,
    grade_commodity_lot,
)


def test_commodity_grading_and_mrl_checks():
    assert len(COMMODITY_STANDARDS_CATALOG) >= 30
    res = grade_commodity_lot("basmati_rice", moisture_pct=12.5, foreign_matter_pct=0.2, damaged_pct=0.4, broken_pct=0.8)
    assert res["assigned_grade"] == "Export Grade"
    assert res["export_eligible"] is True

    bad = grade_commodity_lot("groundnut", moisture_pct=12.0, foreign_matter_pct=2.0, damaged_pct=4.0)
    assert bad["assigned_grade"] == "Reject / Re-clean"
    assert bad["recommended_weight_deduction_pct"] > 4.0

    mrl = evaluate_export_mrl_against_standard("table_grapes", {"azoxystrobin": 0.4, "chlorpyrifos": 0.05})
    assert mrl["export_mrl_passed"] is False
