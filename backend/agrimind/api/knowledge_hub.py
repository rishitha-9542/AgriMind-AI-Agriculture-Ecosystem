"""Phase 10 Agronomy, IPM, Commodity Standards, Agro-Climatic & Equipment Knowledge Hub API."""

from flask import Blueprint, jsonify, request

from ml.inference.crop_agronomy_catalog import list_catalog_crops, score_crop_suitability_matrix
from ml.inference.ipm_knowledge_matrix import lookup_crop_ipm_protocols, plan_resistance_safe_spray_sequence

from agrimind.common.decorators import permissions_required
from agrimind.common.errors import ApiError
from agrimind.services.agroclimatic_zones_service import lookup_zone_by_state
from agrimind.services.commodity_standards_catalog import (
    COMMODITY_STANDARDS_CATALOG,
    evaluate_export_mrl_against_standard,
    grade_commodity_lot,
)
from agrimind.services.equipment_telemetry_catalog import EQUIPMENT_ENGINEERING_CATALOG, compute_equipment_tco

knowledge_bp = Blueprint("knowledge", __name__)


@knowledge_bp.get("/crops")
@permissions_required("ai:history_read")
def get_crops_catalog():
    items = list_catalog_crops(season=request.args.get("season"), category=request.args.get("category"))
    return jsonify({"status": "ok", "data": {"items": items}}), 200


@knowledge_bp.post("/crops/suitability-matrix")
@permissions_required("ai:predict")
def post_crop_suitability():
    p = request.get_json(silent=True) or {}
    items = score_crop_suitability_matrix(
        soil_ph=float(p.get("soil_ph", 6.8)),
        soil_ec_ds_m=float(p.get("soil_ec_ds_m", 1.2)),
        available_water_mm=float(p.get("available_water_mm", 550.0)),
        season=p.get("season", "kharif"),
        prev_crop_key=p.get("prev_crop_key"),
        top_k=int(p.get("top_k", 8)),
    )
    return jsonify({"status": "ok", "data": {"items": items}}), 200


@knowledge_bp.get("/ipm/<string:crop_key>")
@permissions_required("ai:history_read")
def get_crop_ipm(crop_key: str):
    return jsonify({"status": "ok", "data": {"items": lookup_crop_ipm_protocols(crop_key)}}), 200


@knowledge_bp.post("/ipm/spray-plan")
@permissions_required("ai:predict")
def post_spray_plan():
    p = request.get_json(silent=True) or {}
    try:
        res = plan_resistance_safe_spray_sequence(
            crop_key=p.get("crop_key", "rice"),
            target_key=p.get("target_key", "rice_blast"),
            recent_moa_codes=p.get("recent_moa_codes") or [],
            days_to_harvest=int(p.get("days_to_harvest", 30)),
        )
    except ValueError as exc:
        raise ApiError(str(exc), status_code=400, code="INVALID_IPM_TARGET") from exc
    return jsonify({"status": "ok", "data": res}), 200


@knowledge_bp.get("/commodities")
@permissions_required("quality:read")
def get_commodities():
    return jsonify({"status": "ok", "data": {"items": [c.__dict__ for c in COMMODITY_STANDARDS_CATALOG.values()]}}), 200


@knowledge_bp.post("/commodities/grade")
@permissions_required("quality:read")
def post_grade_commodity():
    p = request.get_json(silent=True) or {}
    try:
        res = grade_commodity_lot(
            commodity_key=p.get("commodity_key", "wheat"),
            moisture_pct=float(p.get("moisture_pct", 12.0)),
            foreign_matter_pct=float(p.get("foreign_matter_pct", 0.5)),
            damaged_pct=float(p.get("damaged_pct", 1.0)),
            broken_pct=float(p.get("broken_pct", 1.0)),
        )
    except ValueError as exc:
        raise ApiError(str(exc), status_code=400, code="UNKNOWN_COMMODITY") from exc
    return jsonify({"status": "ok", "data": res}), 200


@knowledge_bp.post("/commodities/mrl-check")
@permissions_required("quality:read")
def post_mrl_check():
    p = request.get_json(silent=True) or {}
    try:
        res = evaluate_export_mrl_against_standard(p.get("commodity_key", "table_grapes"), p.get("residues") or {})
    except ValueError as exc:
        raise ApiError(str(exc), status_code=400, code="UNKNOWN_COMMODITY") from exc
    return jsonify({"status": "ok", "data": res}), 200


@knowledge_bp.get("/agro-zones")
@permissions_required("ai:history_read")
def get_agro_zones():
    state = request.args.get("state", "")
    return jsonify({"status": "ok", "data": {"items": lookup_zone_by_state(state)}}), 200


@knowledge_bp.get("/equipment-specs")
@permissions_required("equipment:read")
def get_equipment_specs():
    return jsonify({"status": "ok", "data": {"items": [e.__dict__ for e in EQUIPMENT_ENGINEERING_CATALOG.values()]}}), 200


@knowledge_bp.post("/equipment-tco")
@permissions_required("equipment:read")
def post_equipment_tco():
    p = request.get_json(silent=True) or {}
    try:
        res = compute_equipment_tco(
            model_code=p.get("model_code", "TRAC-50"),
            annual_hours=float(p.get("annual_hours", 600.0)),
            target_area_ha=float(p.get("target_area_ha", 50.0)),
        )
    except ValueError as exc:
        raise ApiError(str(exc), status_code=400, code="UNKNOWN_EQUIPMENT") from exc
    return jsonify({"status": "ok", "data": res}), 200
