"""Irrigation Scheduling & Water Management API Blueprint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.common.errors import ApiError
from agrimind.common.pagination import get_pagination_params
from agrimind.schemas.irrigation_schemas import IrrigationScheduleCreateSchema, IrrigationScheduleUpdateSchema
from agrimind.services.irrigation_service import IrrigationScheduleService

irrigation_bp = Blueprint("irrigation", __name__)
schedule_create_schema = IrrigationScheduleCreateSchema()
schedule_update_schema = IrrigationScheduleUpdateSchema()


def _parse_int_arg(name: str) -> int | None:
    raw = request.args.get(name)
    if raw is None or raw == "":
        return None
    if not raw.isdigit():
        raise ApiError(f"Invalid integer value for '{name}'.", status_code=400, code="INVALID_PARAMETER")
    return int(raw)


@irrigation_bp.get("/schedules")
@permissions_required("irrigation:read")
def list_schedules():
    user = get_current_user()
    page, per_page = get_pagination_params()
    data = IrrigationScheduleService.list_schedules(
        user=user,
        page=page,
        per_page=per_page,
        farm_id=_parse_int_arg("farm_id"),
        plot_id=_parse_int_arg("plot_id"),
        status=request.args.get("status"),
        method=request.args.get("method"),
        search=request.args.get("search"),
    )
    return jsonify({"status": "ok", "data": data}), 200


@irrigation_bp.post("/schedules")
@permissions_required("irrigation:manage")
def create_schedule():
    user = get_current_user()
    payload = schedule_create_schema.load(request.get_json(silent=True) or {})
    record = IrrigationScheduleService.create_schedule(user, payload)
    return jsonify({"status": "ok", "data": record}), 201


@irrigation_bp.get("/schedules/<int:schedule_id>")
@permissions_required("irrigation:read")
def get_schedule(schedule_id: int):
    user = get_current_user()
    record = IrrigationScheduleService.get_schedule(user, schedule_id)
    return jsonify({"status": "ok", "data": record}), 200


@irrigation_bp.put("/schedules/<int:schedule_id>")
@permissions_required("irrigation:manage")
def update_schedule(schedule_id: int):
    user = get_current_user()
    payload = schedule_update_schema.load(request.get_json(silent=True) or {})
    record = IrrigationScheduleService.update_schedule(user, schedule_id, payload)
    return jsonify({"status": "ok", "data": record}), 200


@irrigation_bp.post("/schedules/<int:schedule_id>/pause")
@permissions_required("irrigation:manage")
def pause_schedule(schedule_id: int):
    user = get_current_user()
    record = IrrigationScheduleService.transition_status(user, schedule_id, "paused")
    return jsonify({"status": "ok", "data": record}), 200


@irrigation_bp.post("/schedules/<int:schedule_id>/resume")
@permissions_required("irrigation:manage")
def resume_schedule(schedule_id: int):
    user = get_current_user()
    record = IrrigationScheduleService.transition_status(user, schedule_id, "active")
    return jsonify({"status": "ok", "data": record}), 200


@irrigation_bp.post("/schedules/<int:schedule_id>/complete")
@permissions_required("irrigation:manage")
def complete_schedule(schedule_id: int):
    user = get_current_user()
    record = IrrigationScheduleService.transition_status(user, schedule_id, "completed")
    return jsonify({"status": "ok", "data": record}), 200


@irrigation_bp.post("/schedules/<int:schedule_id>/mark-executed")
@permissions_required("irrigation:manage")
def execute_schedule(schedule_id: int):
    user = get_current_user()
    record = IrrigationScheduleService.mark_executed(user, schedule_id)
    return jsonify({"status": "ok", "data": record}), 200


@irrigation_bp.delete("/schedules/<int:schedule_id>")
@permissions_required("irrigation:manage")
def delete_schedule(schedule_id: int):
    user = get_current_user()
    IrrigationScheduleService.delete_schedule(user, schedule_id)
    return jsonify({"status": "ok", "message": "Irrigation schedule deleted successfully."}), 200
