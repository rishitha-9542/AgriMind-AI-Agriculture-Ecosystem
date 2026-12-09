"""Unit tests for Mandi price forecasting, seed viability, and cold-chain Q10 kinetics."""

from ml.inference.cold_chain_spoilage_kinetics import simulate_cold_chain_quality
from ml.inference.crop_price_forecaster import analyze_mandi_basis_arbitrage, holt_linear_forecast
from ml.inference.seed_viability_model import predict_seed_germination


def test_holt_price_forecast_and_basis_arbitrage():
    fc = holt_linear_forecast([2100, 2140, 2190, 2230, 2280, 2340], horizon=5)
    assert fc["marketing_signal"] == "hold_inventory_bullish"
    assert len(fc["forecast"]) == 5
    assert fc["forecast"][-1]["ci_95_high"] > fc["forecast"][-1]["point_forecast"]

    arb = analyze_mandi_basis_arbitrage(2100, 2450, transport_cost_per_quintal=140)
    assert arb["arbitrage_spread_inr_qtl"] > 100.0
    assert arb["recommended_market"] == "terminal_mandi"


def test_seed_viability_decays_faster_under_warm_humid_storage():
    cool_dry = predict_seed_germination("soybean", 92.0, moisture_pct=9.0, storage_temp_c=15.0, storage_days=180)
    warm_wet = predict_seed_germination("soybean", 92.0, moisture_pct=14.0, storage_temp_c=32.0, storage_days=180)
    assert cool_dry["current_germination_pct"] > warm_wet["current_germination_pct"]
    assert cool_dry["certified_viable"] is True


def test_cold_chain_kinetics_flags_warm_excursion_and_chilling():
    warm_tomato = simulate_cold_chain_quality("tomato", [24.0] * 72, lot_mass_tonnes=4.0)
    opt_tomato = simulate_cold_chain_quality("tomato", [12.5] * 72, lot_mass_tonnes=4.0)
    assert warm_tomato["remaining_shelf_life_days_at_optimal"] < opt_tomato["remaining_shelf_life_days_at_optimal"]
    assert warm_tomato["heat_excursion_hours"] == 72

    chilled_mango = simulate_cold_chain_quality("mango", [4.0] * 10, lot_mass_tonnes=2.0)
    assert chilled_mango["chilling_injury_hours"] == 10
    assert chilled_mango["dispatch_priority"] == "urgent_fefo"
