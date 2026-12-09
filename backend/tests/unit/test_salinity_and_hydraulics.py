"""Unit tests for soil salinity reclamation and irrigation hydraulic solver."""

from ml.inference.irrigation_hydraulic_solver import (
    christiansen_f_factor,
    evaluate_emitter_uniformity,
    hazen_williams_head_loss_m,
    size_irrigation_pump,
)
from ml.inference.soil_salinity_leaching import assess_soil_salinity_and_gypsum, compute_sar


def test_salinity_classifies_sodic_and_computes_gypsum():
    sar = compute_sar(na_meq_l=24.0, ca_meq_l=1.5, mg_meq_l=0.5)
    assert sar > 20.0
    res = assess_soil_salinity_and_gypsum(
        ec_soil_ds_m=2.2,
        na_meq_l=24.0,
        ca_meq_l=1.5,
        mg_meq_l=0.5,
        cec_meq_100g=20.0,
        target_esp_pct=10.0,
    )
    assert res["hazard_class"] == "sodic"
    assert res["gypsum_commercial_75pct_tonnes_ha"] > res["gypsum_pure_tonnes_ha"] > 0.0
    assert 0.0 < res["leaching_requirement"]["leaching_fraction"] < 0.5


def test_hydraulics_friction_uniformity_and_pump_sizing():
    f_100 = christiansen_f_factor(100)
    assert 0.34 <= f_100 <= 0.37
    hf = hazen_williams_head_loss_m(flow_lps=4.0, pipe_inner_diameter_mm=63.0, length_m=150.0)
    assert hf > 0.5

    uni = evaluate_emitter_uniformity([3.9, 4.0, 4.1, 3.8, 4.0, 4.1, 3.9, 4.0])
    assert uni["emission_uniformity_pct"] > 93.0
    assert uni["uniformity_grade"] == "excellent"

    pump = size_irrigation_pump(
        total_flow_lps=5.5,
        static_lift_m=18.0,
        operating_pressure_bar=1.5,
        mainline_diameter_mm=75.0,
        mainline_length_m=180.0,
    )
    assert pump["total_dynamic_head_m"] > 35.0
    assert pump["recommended_motor_hp"] > 2.0
