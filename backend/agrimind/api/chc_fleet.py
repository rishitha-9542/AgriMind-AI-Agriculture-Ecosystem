"""Phase 10 Custom Hiring Center (CHC) & Drone-as-a-Service API Blueprint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.services.chc_fleet_service import ChcFleetService

chc_bp = Blueprint("chc", __name__)


@chc_bp.get("/centers")
@permissions_required("equipment:read")
def list_centers():
    return jsonify({"status": "ok", "data": {"items": ChcFleetService.list_centers(get_current_user())}}), 200


@chc_bp.post("/centers")
@permissions_required("equipment:manage")
def create_center():
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": ChcFleetService.create_center(get_current_user(), payload)}), 201


@chc_bp.get("/dispatches")
@permissions_required("equipment:read")
def list_dispatches():
    return jsonify({"status": "ok", "data": {"items": ChcFleetService.list_dispatches(get_current_user())}}), 200


@chc_bp.post("/dispatches")
@permissions_required("equipment:manage")
def create_dispatch():
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": ChcFleetService.create_dispatch(get_current_user(), payload)}), 201


@chc_bp.post("/dispatches/<int:dispatch_id>/complete")
@permissions_required("equipment:manage")
def complete_dispatch(dispatch_id: int):
    return jsonify({"status": "ok", "data": ChcFleetService.complete_dispatch(get_current_user(), dispatch_id)}), 200
