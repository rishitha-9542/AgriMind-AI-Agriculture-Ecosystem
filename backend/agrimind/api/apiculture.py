"""Phase 10 Apiculture & Pollination API Blueprint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.services.apiculture_service import ApicultureService

apiculture_bp = Blueprint("apiculture", __name__)


@apiculture_bp.get("/colonies")
@permissions_required("operations:read")
def list_colonies():
    return jsonify({"status": "ok", "data": {"items": ApicultureService.list_colonies(get_current_user())}}), 200


@apiculture_bp.post("/colonies")
@permissions_required("operations:manage")
def create_colony():
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": ApicultureService.create_colony(get_current_user(), payload)}), 201


@apiculture_bp.get("/pollination")
@permissions_required("operations:read")
def list_pollination():
    return jsonify({"status": "ok", "data": {"items": ApicultureService.list_contracts(get_current_user())}}), 200


@apiculture_bp.post("/pollination")
@permissions_required("operations:manage")
def create_pollination():
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": ApicultureService.create_pollination_contract(get_current_user(), payload)}), 201


@apiculture_bp.get("/honey-lots")
@permissions_required("operations:read")
def list_honey():
    return jsonify({"status": "ok", "data": {"items": ApicultureService.list_honey_lots(get_current_user())}}), 200


@apiculture_bp.post("/honey-lots")
@permissions_required("operations:manage")
def create_honey():
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": ApicultureService.harvest_honey_lot(get_current_user(), payload)}), 201
