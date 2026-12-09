"""Phase 9 Farm Workforce & Payroll API Blueprint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.services.workforce_service import WorkforceService

workforce_bp = Blueprint("workforce", __name__)


@workforce_bp.get("/workers")
@permissions_required("operations:read")
def list_workers():
    return jsonify({"status": "ok", "data": {"items": WorkforceService.list_workers(get_current_user())}}), 200


@workforce_bp.post("/workers")
@permissions_required("operations:manage")
def create_worker():
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": WorkforceService.create_worker(get_current_user(), payload)}), 201


@workforce_bp.get("/attendance")
@permissions_required("operations:read")
def list_attendance():
    return jsonify({"status": "ok", "data": {"items": WorkforceService.list_attendance(get_current_user())}}), 200


@workforce_bp.post("/attendance")
@permissions_required("operations:manage")
def log_attendance():
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": WorkforceService.log_attendance(get_current_user(), payload)}), 201


@workforce_bp.get("/payrolls")
@permissions_required("operations:read")
def list_payrolls():
    return jsonify({"status": "ok", "data": {"items": WorkforceService.list_payrolls(get_current_user())}}), 200


@workforce_bp.post("/payrolls")
@permissions_required("operations:manage")
def run_payroll():
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": WorkforceService.run_payroll(get_current_user(), payload)}), 201
