"""Unit tests for frost radiation, greenhouse VPD, silage fermentation, and actuarial pricing."""

from ml.inference.crop_insurance_actuarial import price_yield_index_policy
from ml.inference.frost_radiation_balance import forecast_nocturnal_frost
from ml.inference.greenhouse_vpd_controller import recommend_greenhouse_actuators
from ml.inference.silage_fermentation_model import evaluate_silage_fermentation


def test_frost_forecast_and_greenhouse_vpd():
    frost = forecast_nocturnal_frost(sunset_temp_c=6.5, sunset_rh_pct=45.0, cloud_cover_fraction=0.05, wind_speed_ms=0.5)
    assert frost["projected_min_temp_c"] < 1.5
    assert frost["frost_type"] == "radiation_frost"
    assert frost["severity"] in ("frost_alert_protect", "severe_freeze_emergency")

    gh = recommend_greenhouse_actuators(inside_temp_c=33.0, inside_rh_pct=35.0, crop_stage="vegetative", solar_wm2=820.0)
    assert gh["vpd_status"] == "too_dry_high_vpd"
    assert "activate_evaporative_pad_and_exhaust_fans" in gh["actuator_commands"]
    assert "deploy_50pct_aluminet_shade_screen" in gh["actuator_commands"]


def test_silage_fermentation_and_actuarial_pricing():
    sil = evaluate_silage_fermentation("maize", dry_matter_pct=34.0, wsc_pct_dm=12.0, buffering_capacity_meq_100g=28.0)
    assert sil["ensiling_grade"] == "excellent"
    assert sil["predicted_final_ph"] <= 4.1

    pol = price_yield_index_policy([4200, 4500, 3100, 4400, 2600, 4600], coverage_level_pct=85.0, sum_insured_inr_ha=60000)
    assert pol["pure_premium_inr_ha"] > 0
    assert pol["commercial_gross_premium_inr_ha"] > pol["pure_premium_inr_ha"]
