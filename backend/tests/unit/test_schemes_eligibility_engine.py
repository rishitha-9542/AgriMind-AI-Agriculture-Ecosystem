"""Unit & API tests for Agricultural Schemes Eligibility Engine."""

from ml.inference.schemes_eligibility_engine import AGRI_SCHEME_CATALOG, evaluate_scheme_eligibility


def test_schemes_eligibility_engine_filters_fpo_and_land_caps():
    assert len(AGRI_SCHEME_CATALOG) >= 35
    indiv = evaluate_scheme_eligibility(land_area_ha=1.5, is_fpo_member=False)
    fpo = evaluate_scheme_eligibility(land_area_ha=1.5, is_fpo_member=True)
    assert len(fpo) > len(indiv)
    assert any(item["scheme_code"] == "PM-KISAN" for item in indiv)
    assert any(item["scheme_code"] == "SMAM-DRONE" for item in fpo)
    assert all(item["scheme_code"] != "SMAM-DRONE" for item in indiv)
