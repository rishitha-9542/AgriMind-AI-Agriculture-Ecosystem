"""Unit tests for 64-Variety Crop Germplasm Database."""

from ml.inference.variety_trait_database import CROP_VARIETY_DATABASE, recommend_varieties


def test_variety_database_filters_by_zone_and_duration():
    assert len(CROP_VARIETY_DATABASE) >= 60
    short_rice = recommend_varieties("rice", max_duration_days=120)
    assert any(v["variety_name"] == "Sahbhagi Dhan" for v in short_rice)

    punjab_wheat = recommend_varieties("wheat", zone_code="trans_gangetic")
    assert len(punjab_wheat) >= 4
    assert punjab_wheat[0]["yield_potential_t_ha"] >= 5.5
