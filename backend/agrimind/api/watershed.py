"""Phase 10 Watershed Conservation & Agroforestry API Blueprint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.services.watershed_service import WatershedService

watershed_bp = Blueprint("watershed", __name__)


@watershed_bp.get("/structures")
@permissions_required("carbon:read")
def list_structures():
    return jsonify({"status": "ok", "data": {"items": WatershedService.list_structures(get_current_user())}}), 200


@watershed_bp.post("/structures")
@permissions_required("carbon:manage")
def create_structure():
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": WatershedService.create_structure(get_current_user(), payload)}), 201


@watershed_bp.post("/structures/<int:structure_id>/harvest-runoff")
@permissions_required("carbon:manage")
def harvest_runoff(structure_id: int):
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": WatershedService.update_storage(get_current_user(), structure_id, float(payload.get("rainfall_mm", 0)))}), 200


@watershed_bp.get("/agroforestry")
@permissions_required("carbon:read")
def list_trees():
    return jsonify({"status": "ok", "data": {"items": WatershedService.list_tree_stands(get_current_user())}}), 200


@watershed_bp.post("/agroforestry")
@permissions_required("carbon:manage")
def create_trees():
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": WatershedService.register_tree_stand(get_current_user(), payload)}), 201
