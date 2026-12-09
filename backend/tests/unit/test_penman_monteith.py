"""Unit tests for FAO-56 Penman-Monteith ET0 and soil water balance simulation."""

from ml.inference.evapotranspiration_penman import (
    DailyWeatherInput,
    compute_penman_monteith_et0,
    effective_rainfall_usda,
    simulate_crop_water_balance,
)


def test_penman_monteith_produces_realistic_daily_et0():
    obs = DailyWeatherInput(
        t_min_c=19.0,
        t_max_c=33.0,
        rh_min_pct=32.0,
        rh_max_pct=78.0,
        wind_speed_2m_ms=2.4,
        sunshine_hours=9.2,
        day_of_year=150,
        latitude_deg=22.5,
        elevation_m=300.0,
    )
    res = compute_penman_monteith_et0(obs)
    assert 3.5 <= res.et0_mm_day <= 8.5
    assert res.net_radiation_mj_m2 > 8.0
    assert res.vapor_pressure_deficit_kpa > 0.8
    assert res.aerodynamic_term_mm > 0.0
    assert res.radiation_term_mm > 0.0


def test_effective_rainfall_scales_properly():
    assert effective_rainfall_usda(1.0) == 0.0
    assert effective_rainfall_usda(20.0) == 16.4
    assert effective_rainfall_usda(80.0) > 50.0


def test_water_balance_triggers_irrigation_and_resets_depletion():
    hot_dry = DailyWeatherInput(
        t_min_c=22.0,
        t_max_c=38.0,
        rh_min_pct=20.0,
        rh_max_pct=55.0,
        wind_speed_2m_ms=3.1,
        solar_radiation_mj_m2=24.0,
        rainfall_mm=0.0,
        day_of_year=135,
        latitude_deg=18.5,
    )
    sim = simulate_crop_water_balance(
        [hot_dry] * 14,
        crop_name="maize",
        growth_stage="mid",
        soil_type="Sandy",
        root_depth_m=0.6,
        initial_depletion_mm=10.0,
        application_efficiency=0.90,
    )
    assert sim["summary"]["irrigation_events"] >= 2
    assert sim["summary"]["total_gross_irrigation_mm"] > sim["summary"]["total_net_irrigation_mm"]
    assert sim["readily_available_water_mm"] < sim["total_available_water_mm"]
