"""Phase 10 Protected Cultivation & Hydroponics API Blueprint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.services.polyhouse_service import PolyhouseService

polyhouse_bp = Blueprint("polyhouse", __name__)


@polyhouse_bp.get("/bays")
@permissions_required("irrigation:read")
def list_bays():
    return jsonify({"status": "ok", "data": {"items": PolyhouseService.list_bays(get_current_user())}}), 200


@polyhouse_bp.post("/bays")
@permissions_required("irrigation:manage")
def create_bay():
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": PolyhouseService.create_bay(get_current_user(), payload)}), 201


@polyhouse_bp.get("/doses")
@permissions_required("irrigation:read")
def list_doses():
    return jsonify({"status": "ok", "data": {"items": PolyhouseService.list_doses(get_current_user())}}), 200


@polyhouse_bp.post("/doses")
@permissions_required("irrigation:manage")
def create_dose():
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": PolyhouseService.log_reservoir_dose(get_current_user(), payload)}), 201
