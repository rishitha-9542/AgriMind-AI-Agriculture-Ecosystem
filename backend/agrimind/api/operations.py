"""Phase 6 Agronomic Calendar, Crew Work Orders & Harvest Readiness API Blueprint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.services.field_operations_service import FieldOperationsService

operations_bp = Blueprint("operations", __name__)


@operations_bp.get("/summary")
@permissions_required("operations:read")
def operations_summary():
    user = get_current_user()
    return jsonify({"status": "ok", "data": FieldOperationsService.operations_summary(user)}), 200


@operations_bp.get("/tasks")
@permissions_required("operations:read")
def list_field_tasks():
    user = get_current_user()
    page = max(1, int(request.args.get("page", 1)))
    per_page = min(100, max(1, int(request.args.get("per_page", 25))))
    filters = {
        "farm_id": request.args.get("farm_id"),
        "plot_id": request.args.get("plot_id"),
        "status": request.args.get("status"),
        "task_type": request.args.get("task_type"),
    }
    return jsonify({"status": "ok", "data": FieldOperationsService.list_tasks(user, filters, page, per_page)}), 200


@operations_bp.post("/tasks")
@permissions_required("operations:manage")
def create_field_task():
    user = get_current_user()
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": FieldOperationsService.create_task(user, payload)}), 201


@operations_bp.post("/calendar/generate")
@permissions_required("operations:manage")
def generate_crop_calendar():
    user = get_current_user()
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": FieldOperationsService.generate_crop_calendar(user, payload)}), 201


@operations_bp.patch("/tasks/<int:task_id>/status")
@permissions_required("operations:manage")
def update_task_status(task_id: int):
    user = get_current_user()
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": FieldOperationsService.update_task_status(user, task_id, payload)}), 200


@operations_bp.post("/harvest-readiness/evaluate")
@permissions_required("operations:manage")
def evaluate_harvest_readiness():
    user = get_current_user()
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": FieldOperationsService.evaluate_plot_readiness(user, payload)}), 201


@operations_bp.get("/harvest-readiness")
@permissions_required("operations:read")
def list_harvest_readiness():
    user = get_current_user()
    farm_id_raw = request.args.get("farm_id")
    farm_id = int(farm_id_raw) if farm_id_raw and farm_id_raw.isdigit() else None
    return jsonify({"status": "ok", "data": {"items": FieldOperationsService.list_readiness_checks(user, farm_id)}}), 200
