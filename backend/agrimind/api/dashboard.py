"""Role-specific dashboard summary endpoint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import any_permission_required, get_current_user
from agrimind.services.executive_pulse_service import ExecutivePulseService
from agrimind.services.farm_service import FarmService
from agrimind.services.mobile_field_service import MobileFieldService

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.get("/summary")
@any_permission_required("dashboard:admin", "dashboard:farmer", "dashboard:agronomist", "dashboard:field_officer")
def get_dashboard_summary():
    user = get_current_user()
    summary = FarmService.get_dashboard_summary(user)
    return jsonify({"status": "ok", "data": summary}), 200


@dashboard_bp.get("/mobile-summary")
@any_permission_required("dashboard:admin", "dashboard:farmer", "dashboard:agronomist", "dashboard:field_officer")
def get_mobile_summary():
    user = get_current_user()
    return jsonify({"status": "ok", "data": MobileFieldService.get_mobile_summary(user)}), 200


@dashboard_bp.post("/mobile-sync")
@any_permission_required("dashboard:admin", "dashboard:farmer", "dashboard:agronomist", "dashboard:field_officer")
def sync_mobile_offline_batch():
    user = get_current_user()
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": MobileFieldService.sync_offline_batch(user, payload)}), 200


@dashboard_bp.get("/mobile-captures")
@any_permission_required("dashboard:admin", "dashboard:farmer", "dashboard:agronomist", "dashboard:field_officer")
def list_mobile_captures():
    user = get_current_user()
    page = max(1, int(request.args.get("page", 1)))
    per_page = min(100, max(1, int(request.args.get("per_page", 20))))
    return jsonify({"status": "ok", "data": MobileFieldService.list_captures(user, page, per_page)}), 200


@dashboard_bp.get("/mobile-batches")
@any_permission_required("dashboard:admin", "dashboard:farmer", "dashboard:agronomist", "dashboard:field_officer")
def list_mobile_batches():
    user = get_current_user()
    return jsonify({"status": "ok", "data": {"items": MobileFieldService.list_batches(user)}}), 200


@dashboard_bp.post("/mobile-captures/<int:capture_id>/resolve-conflict")
@any_permission_required("dashboard:admin", "dashboard:farmer", "dashboard:agronomist", "dashboard:field_officer")
def resolve_mobile_capture_conflict(capture_id: int):
    user = get_current_user()
    payload = request.get_json(silent=True) or {}
    rec = MobileFieldService.resolve_capture_conflict(user, capture_id, payload.get("resolution", ""))
    return jsonify({"status": "ok", "data": rec}), 200


@dashboard_bp.get("/executive-pulse")
@any_permission_required("dashboard:admin", "dashboard:farmer", "dashboard:agronomist", "dashboard:field_officer")
def get_executive_pulse():
    user = get_current_user()
    return jsonify({"status": "ok", "data": ExecutivePulseService.compute_phase6_kpis(user)}), 200


@dashboard_bp.get("/executive-insights")
@any_permission_required("dashboard:admin", "dashboard:farmer", "dashboard:agronomist", "dashboard:field_officer")
def get_executive_insights():
    user = get_current_user()
    return jsonify({"status": "ok", "data": ExecutivePulseService.build_executive_insights(user)}), 200
