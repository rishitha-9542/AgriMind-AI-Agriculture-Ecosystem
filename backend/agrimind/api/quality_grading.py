"""Phase 6 Post-Harvest Grain Quality Assay & Milling Recovery API Blueprint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.services.quality_grading_service import QualityGradingService

quality_bp = Blueprint("quality_grading", __name__)


@quality_bp.get("/assays")
@permissions_required("quality:read")
def list_assays():
    user = get_current_user()
    farm_id_raw = request.args.get("farm_id")
    farm_id = int(farm_id_raw) if farm_id_raw and farm_id_raw.isdigit() else None
    page = max(1, int(request.args.get("page", 1)))
    per_page = min(100, max(1, int(request.args.get("per_page", 20))))
    return jsonify({"status": "ok", "data": QualityGradingService.list_assays(user, farm_id, page, per_page)}), 200


@quality_bp.post("/assays")
@permissions_required("quality:manage")
def create_assay():
    user = get_current_user()
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": QualityGradingService.record_assay(user, payload)}), 201


@quality_bp.get("/processing-runs")
@permissions_required("quality:read")
def list_processing_runs():
    user = get_current_user()
    farm_id_raw = request.args.get("farm_id")
    farm_id = int(farm_id_raw) if farm_id_raw and farm_id_raw.isdigit() else None
    return jsonify({"status": "ok", "data": {"items": QualityGradingService.list_processing_runs(user, farm_id)}}), 200


@quality_bp.post("/processing-runs")
@permissions_required("quality:manage")
def create_processing_run():
    user = get_current_user()
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": QualityGradingService.record_processing_run(user, payload)}), 201
