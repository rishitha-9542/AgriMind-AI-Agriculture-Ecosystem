"""Irrigation Scheduling & Water Management API Blueprint."""

from datetime import date

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.common.errors import ApiError
from agrimind.common.pagination import get_pagination_params
from agrimind.schemas.irrigation_schemas import (
    CropWaterRequirementSchema,
    IrrigationScheduleCreateSchema,
    IrrigationScheduleUpdateSchema,
    WaterBudgetCreateSchema,
    WaterLogCreateSchema,
)
from agrimind.services.crop_water_service import CropWaterEngine
from agrimind.services.irrigation_service import (
    FertigationService,
    IrrigationScheduleService,
    PumpTelemetryService,
    WaterConsumptionService,
)

irrigation_bp = Blueprint("irrigation", __name__)
schedule_create_schema = IrrigationScheduleCreateSchema()
schedule_update_schema = IrrigationScheduleUpdateSchema()
water_log_create_schema = WaterLogCreateSchema()
water_budget_create_schema = WaterBudgetCreateSchema()
crop_water_schema = CropWaterRequirementSchema()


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


def _parse_date_arg(name: str) -> date | None:
    raw = request.args.get(name)
    if not raw:
        return None
    try:
        return date.fromisoformat(raw)
    except ValueError as exc:
        raise ApiError(f"Invalid ISO date for '{name}'.", status_code=400, code="INVALID_PARAMETER") from exc


@irrigation_bp.get("/logs")
@permissions_required("irrigation:read")
def list_water_logs():
    user = get_current_user()
    page, per_page = get_pagination_params()
    data = WaterConsumptionService.list_logs(
        user=user,
        page=page,
        per_page=per_page,
        farm_id=_parse_int_arg("farm_id"),
        plot_id=_parse_int_arg("plot_id"),
        water_source=request.args.get("water_source"),
        date_from=_parse_date_arg("date_from"),
        date_to=_parse_date_arg("date_to"),
    )
    return jsonify({"status": "ok", "data": data}), 200


@irrigation_bp.post("/logs")
@permissions_required("irrigation:manage")
def create_water_log():
    user = get_current_user()
    payload = water_log_create_schema.load(request.get_json(silent=True) or {})
    record = WaterConsumptionService.create_log(user, payload)
    return jsonify({"status": "ok", "data": record}), 201


@irrigation_bp.delete("/logs/<int:log_id>")
@permissions_required("irrigation:manage")
def delete_water_log(log_id: int):
    user = get_current_user()
    WaterConsumptionService.delete_log(user, log_id)
    return jsonify({"status": "ok", "message": "Water consumption log deleted successfully."}), 200


@irrigation_bp.get("/budgets")
@permissions_required("irrigation:read")
def list_water_budgets():
    user = get_current_user()
    page, per_page = get_pagination_params()
    data = WaterConsumptionService.list_budgets(user, page, per_page, farm_id=_parse_int_arg("farm_id"))
    return jsonify({"status": "ok", "data": data}), 200


@irrigation_bp.post("/budgets")
@permissions_required("irrigation:manage")
def create_water_budget():
    user = get_current_user()
    payload = water_budget_create_schema.load(request.get_json(silent=True) or {})
    record = WaterConsumptionService.create_budget(user, payload)
    return jsonify({"status": "ok", "data": record}), 201


@irrigation_bp.get("/summary")
@permissions_required("irrigation:read")
def get_irrigation_summary():
    user = get_current_user()
    data = WaterConsumptionService.get_summary(user, farm_id=_parse_int_arg("farm_id"))
    return jsonify({"status": "ok", "data": data}), 200


@irrigation_bp.post("/water-requirement")
@permissions_required("irrigation:read")
def calculate_crop_water_requirement():
    user = get_current_user()
    payload = crop_water_schema.load(request.get_json(silent=True) or {})
    data = CropWaterEngine.calculate(user, payload)
    return jsonify({"status": "ok", "data": data}), 200


@irrigation_bp.post("/smart-adjust")
@permissions_required("irrigation:read")
def compute_smart_irrigation_adjustment():
    user = get_current_user()
    body = request.get_json(silent=True) or {}
    plot_id = body.get("plot_id")
    if not isinstance(plot_id, int) or plot_id < 1:
        raise ApiError("Valid plot_id is required.", status_code=400, code="INVALID_PLOT")
    apply_id = body.get("apply_to_schedule_id")
    if apply_id is not None and (not isinstance(apply_id, int) or apply_id < 1):
        raise ApiError("Invalid apply_to_schedule_id.", status_code=400, code="INVALID_SCHEDULE")
    data = IrrigationScheduleService.compute_smart_adjustment(user, plot_id, apply_to_schedule_id=apply_id)
    return jsonify({"status": "ok", "data": data}), 200


@irrigation_bp.get("/pump-telemetry")
@permissions_required("irrigation:read")
def list_pump_telemetry():
    user = get_current_user()
    items = PumpTelemetryService.list_telemetry(user, farm_id=_parse_int_arg("farm_id"))
    return jsonify({"status": "ok", "data": {"items": items}}), 200


@irrigation_bp.post("/pump-telemetry")
@permissions_required("irrigation:manage")
def record_pump_telemetry():
    user = get_current_user()
    body = request.get_json(silent=True) or {}
    rec = PumpTelemetryService.record_telemetry(user, body)
    return jsonify({"status": "ok", "data": rec}), 201


@irrigation_bp.get("/pump-efficiency")
@permissions_required("irrigation:read")
def get_pump_efficiency():
    user = get_current_user()
    summary = PumpTelemetryService.get_efficiency_summary(user, farm_id=_parse_int_arg("farm_id"))
    return jsonify({"status": "ok", "data": summary}), 200


@irrigation_bp.get("/fertigation-runs")
@permissions_required("irrigation:read")
def list_fertigation_runs():
    user = get_current_user()
    items = FertigationService.list_runs(user, plot_id=_parse_int_arg("plot_id"))
    return jsonify({"status": "ok", "data": {"items": items}}), 200


@irrigation_bp.post("/fertigation-runs")
@permissions_required("irrigation:manage")
def create_fertigation_run():
    user = get_current_user()
    body = request.get_json(silent=True) or {}
    rec = FertigationService.create_run(user, body)
    return jsonify({"status": "ok", "data": rec}), 201
