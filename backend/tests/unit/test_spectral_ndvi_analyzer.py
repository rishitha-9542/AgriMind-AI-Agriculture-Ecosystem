"""Unit tests for multispectral vegetation indices and phenology analyzer."""

from ml.inference.spectral_ndvi_analyzer import (
    analyze_band_grid,
    analyze_phenology_series,
    compute_pixel_indices,
)


def test_vegetation_indices_distinguish_healthy_and_bare_soil():
    healthy = compute_pixel_indices(red=0.04, green=0.07, blue=0.03, nir=0.48, red_edge=0.22, swir=0.14)
    bare = compute_pixel_indices(red=0.24, green=0.20, blue=0.16, nir=0.28, red_edge=0.25, swir=0.31)
    assert healthy["ndvi"] > 0.75
    assert healthy["ndre"] > 0.30
    assert bare["ndvi"] < 0.15


def test_band_grid_masks_clouds_and_flags_stress_cells():
    pixels = [
        {"cell_id": "A1", "red": 0.04, "green": 0.07, "blue": 0.03, "nir": 0.48, "red_edge": 0.22, "swir": 0.14},
        {"cell_id": "A2", "red": 0.22, "green": 0.18, "blue": 0.10, "nir": 0.27, "red_edge": 0.23, "swir": 0.34},
        {"cell_id": "C1", "red": 0.45, "green": 0.44, "blue": 0.46, "nir": 0.52, "cloud_mask": True},
    ]
    res = analyze_band_grid(pixels)
    assert res["cloud_masked_pixels"] == 1
    assert res["valid_pixels"] == 2
    assert len(res["stress_hotspots"]) == 1
    assert res["stress_hotspots"][0]["cell_id"] == "A2"


def test_phenology_series_computes_auc_and_detects_abrupt_drop():
    series = [
        {"days_after_sowing": 15, "ndvi": 0.24},
        {"days_after_sowing": 35, "ndvi": 0.58},
        {"days_after_sowing": 50, "ndvi": 0.76},
        {"days_after_sowing": 60, "ndvi": 0.52},
    ]
    out = analyze_phenology_series(series)
    assert out["peak_ndvi"] == 0.76
    assert out["peak_das"] == 50
    assert out["integrated_ndvi_days"] > 20.0
    assert len(out["abrupt_vigor_drops"]) == 1
