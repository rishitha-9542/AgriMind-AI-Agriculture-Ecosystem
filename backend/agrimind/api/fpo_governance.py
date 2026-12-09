"""Phase 8 FPO Cooperative Governance API Blueprint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.services.fpo_governance_service import FpoGovernanceService

fpo_bp = Blueprint("fpo", __name__)


@fpo_bp.get("/organizations")
@permissions_required("marketplace:read")
def list_fpos():
    return jsonify({"status": "ok", "data": {"items": FpoGovernanceService.list_fpos()}}), 200


@fpo_bp.post("/organizations")
@permissions_required("marketplace:sell")
def create_fpo():
    user = get_current_user()
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": FpoGovernanceService.create_fpo(user, payload)}), 201


@fpo_bp.get("/organizations/<int:fpo_id>/members")
@permissions_required("marketplace:read")
def list_members(fpo_id: int):
    return jsonify({"status": "ok", "data": {"items": FpoGovernanceService.list_members(fpo_id)}}), 200


@fpo_bp.post("/organizations/<int:fpo_id>/members")
@permissions_required("marketplace:sell")
def allot_shares(fpo_id: int):
    user = get_current_user()
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": FpoGovernanceService.allot_member_shares(user, fpo_id, payload)}), 201


@fpo_bp.get("/organizations/<int:fpo_id>/dividends")
@permissions_required("marketplace:read")
def list_dividends(fpo_id: int):
    return jsonify({"status": "ok", "data": {"items": FpoGovernanceService.list_dividends(fpo_id)}}), 200


@fpo_bp.post("/organizations/<int:fpo_id>/dividends")
@permissions_required("marketplace:sell")
def declare_dividend(fpo_id: int):
    user = get_current_user()
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": FpoGovernanceService.declare_dividend_run(user, fpo_id, payload)}), 201


@fpo_bp.get("/organizations/<int:fpo_id>/resolutions")
@permissions_required("marketplace:read")
def list_resolutions(fpo_id: int):
    return jsonify({"status": "ok", "data": {"items": FpoGovernanceService.list_resolutions(fpo_id)}}), 200


@fpo_bp.post("/organizations/<int:fpo_id>/resolutions")
@permissions_required("marketplace:sell")
def create_resolution(fpo_id: int):
    user = get_current_user()
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": FpoGovernanceService.create_resolution(user, fpo_id, payload)}), 201


@fpo_bp.post("/resolutions/<int:res_id>/vote")
@permissions_required("marketplace:read")
def vote_resolution(res_id: int):
    user = get_current_user()
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": FpoGovernanceService.cast_vote(user, res_id, payload.get("choice", ""))}), 200
