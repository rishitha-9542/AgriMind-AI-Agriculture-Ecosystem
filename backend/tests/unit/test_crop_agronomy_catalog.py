"""Unit tests for 45-Crop Scientific Agronomy Catalog."""

from ml.inference.crop_agronomy_catalog import (
    CROP_AGRONOMY_CATALOG,
    list_catalog_crops,
    score_crop_suitability_matrix,
)


def test_catalog_contains_45_crops_and_scores_rotation():
    assert len(CROP_AGRONOMY_CATALOG) >= 45
    rabi = list_catalog_crops(season="rabi")
    assert any(c["crop_key"] == "wheat" for c in rabi)

    ranked = score_crop_suitability_matrix(
        soil_ph=7.0,
        soil_ec_ds_m=5.5,
        available_water_mm=420,
        season="rabi",
        prev_crop_key="wheat",
        top_k=5,
    )
    assert len(ranked) == 5
    # Barley tolerates EC=8.0 & breaks wheat monoculture penalty vs wheat itself
    top_keys = [r["crop_key"] for r in ranked]
    assert "barley" in top_keys or "mustard" in top_keys
