"""Phase 9 Interactive Agronomic, Hydraulic, Frost, Salinity & Actuarial Calculators API."""

from flask import Blueprint, jsonify, request

from ml.inference.crop_insurance_actuarial import price_yield_index_policy
from ml.inference.crop_price_forecaster import analyze_mandi_basis_arbitrage, holt_linear_forecast
from ml.inference.evapotranspiration_penman import DailyWeatherInput, compute_penman_monteith_et0
from ml.inference.frost_radiation_balance import forecast_nocturnal_frost
from ml.inference.greenhouse_vpd_controller import recommend_greenhouse_actuators
from ml.inference.irrigation_hydraulic_solver import size_irrigation_pump
from ml.inference.silage_fermentation_model import evaluate_silage_fermentation
from ml.inference.soil_salinity_leaching import assess_soil_salinity_and_gypsum

from agrimind.common.decorators import permissions_required
from agrimind.common.errors import ApiError

calculators_bp = Blueprint("calculators", __name__)


@calculators_bp.post("/penman-et0")
@permissions_required("irrigation:read")
def calc_penman_et0():
    p = request.get_json(silent=True) or {}
    obs = DailyWeatherInput(
        t_min_c=float(p.get("t_min_c", 18.0)),
        t_max_c=float(p.get("t_max_c", 32.0)),
        rh_min_pct=float(p.get("rh_min_pct", 35.0)),
        rh_max_pct=float(p.get("rh_max_pct", 80.0)),
        wind_speed_2m_ms=float(p.get("wind_speed_2m_ms", 2.0)),
        sunshine_hours=p.get("sunshine_hours", 8.5),
        day_of_year=int(p.get("day_of_year", 150)),
        latitude_deg=float(p.get("latitude_deg", 20.0)),
        elevation_m=float(p.get("elevation_m", 250.0)),
    )
    res = compute_penman_monteith_et0(obs)
    return jsonify({"status": "ok", "data": res.__dict__}), 200


@calculators_bp.post("/salinity-gypsum")
@permissions_required("soil:read")
def calc_salinity_gypsum():
    p = request.get_json(silent=True) or {}
    res = assess_soil_salinity_and_gypsum(
        ec_soil_ds_m=float(p.get("ec_soil_ds_m", 2.5)),
        na_meq_l=float(p.get("na_meq_l", 18.0)),
        ca_meq_l=float(p.get("ca_meq_l", 2.0)),
        mg_meq_l=float(p.get("mg_meq_l", 1.0)),
        cec_meq_100g=float(p.get("cec_meq_100g", 18.0)),
        ec_water_ds_m=float(p.get("ec_water_ds_m", 0.9)),
        crop_ec_threshold_ds_m=float(p.get("crop_ec_threshold_ds_m", 3.0)),
    )
    return jsonify({"status": "ok", "data": res}), 200


@calculators_bp.post("/pump-hydraulics")
@permissions_required("irrigation:read")
def calc_pump_hydraulics():
    p = request.get_json(silent=True) or {}
    res = size_irrigation_pump(
        total_flow_lps=float(p.get("total_flow_lps", 5.0)),
        static_lift_m=float(p.get("static_lift_m", 18.0)),
        operating_pressure_bar=float(p.get("operating_pressure_bar", 1.5)),
        mainline_diameter_mm=float(p.get("mainline_diameter_mm", 75.0)),
        mainline_length_m=float(p.get("mainline_length_m", 150.0)),
    )
    return jsonify({"status": "ok", "data": res}), 200


@calculators_bp.post("/frost-risk")
@permissions_required("weather:read")
def calc_frost():
    p = request.get_json(silent=True) or {}
    res = forecast_nocturnal_frost(
        sunset_temp_c=float(p.get("sunset_temp_c", 7.0)),
        sunset_rh_pct=float(p.get("sunset_rh_pct", 50.0)),
        cloud_cover_fraction=float(p.get("cloud_cover_fraction", 0.1)),
        wind_speed_ms=float(p.get("wind_speed_ms", 0.8)),
    )
    return jsonify({"status": "ok", "data": res}), 200


@calculators_bp.post("/greenhouse-vpd")
@permissions_required("weather:read")
def calc_greenhouse():
    p = request.get_json(silent=True) or {}
    res = recommend_greenhouse_actuators(
        inside_temp_c=float(p.get("inside_temp_c", 30.0)),
        inside_rh_pct=float(p.get("inside_rh_pct", 55.0)),
        crop_stage=p.get("crop_stage", "vegetative"),
        solar_wm2=float(p.get("solar_wm2", 600.0)),
    )
    return jsonify({"status": "ok", "data": res}), 200


@calculators_bp.post("/silage-fermentation")
@permissions_required("operations:read")
def calc_silage():
    p = request.get_json(silent=True) or {}
    res = evaluate_silage_fermentation(
        crop_type=p.get("crop_type", "maize"),
        dry_matter_pct=float(p.get("dry_matter_pct", 34.0)),
        wsc_pct_dm=float(p.get("wsc_pct_dm", 11.0)),
    )
    return jsonify({"status": "ok", "data": res}), 200


@calculators_bp.post("/price-forecast")
@permissions_required("marketplace:read")
def calc_price_forecast():
    p = request.get_json(silent=True) or {}
    try:
        fc = holt_linear_forecast(p.get("prices") or [], horizon=int(p.get("horizon", 7)))
    except ValueError as exc:
        raise ApiError(str(exc), status_code=400, code="INVALID_SERIES") from exc
    return jsonify({"status": "ok", "data": fc}), 200


@calculators_bp.post("/mandi-arbitrage")
@permissions_required("marketplace:read")
def calc_arbitrage():
    p = request.get_json(silent=True) or {}
    res = analyze_mandi_basis_arbitrage(
        local_mandi_price_quintal=float(p.get("local_price", 2100.0)),
        terminal_mandi_price_quintal=float(p.get("terminal_price", 2450.0)),
        transport_cost_per_quintal=float(p.get("transport_cost", 150.0)),
    )
    return jsonify({"status": "ok", "data": res}), 200


@calculators_bp.post("/actuarial-insurance")
@permissions_required("finance:read")
def calc_actuarial():
    p = request.get_json(silent=True) or {}
    try:
        res = price_yield_index_policy(
            p.get("historical_yields") or [],
            coverage_level_pct=float(p.get("coverage_level_pct", 80.0)),
            sum_insured_inr_ha=float(p.get("sum_insured_inr_ha", 60000.0)),
        )
    except ValueError as exc:
        raise ApiError(str(exc), status_code=400, code="INSUFFICIENT_HISTORY") from exc
    return jsonify({"status": "ok", "data": res}), 200
