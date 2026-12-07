"""Equipment Rental API Blueprint."""

from datetime import date

from flask import Blueprint, Response, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.common.errors import ApiError
from agrimind.common.pagination import get_pagination_params
from agrimind.schemas.equipment_schemas import (
    EquipmentBookingActionSchema,
    EquipmentBookingCreateSchema,
    EquipmentCreateSchema,
    EquipmentMaintenanceSchema,
    EquipmentReturnSchema,
    EquipmentUpdateSchema,
    EquipmentUsageLogCreateSchema,
)
from agrimind.services.equipment_booking_service import EquipmentBookingService
from agrimind.services.equipment_service import EquipmentCatalogService
from agrimind.services.equipment_usage_service import EquipmentUsageService

equipment_bp = Blueprint("equipment", __name__)
asset_create_schema = EquipmentCreateSchema()
asset_update_schema = EquipmentUpdateSchema()
maintenance_schema = EquipmentMaintenanceSchema()
booking_create_schema = EquipmentBookingCreateSchema()
booking_action_schema = EquipmentBookingActionSchema()
return_schema = EquipmentReturnSchema()
usage_log_schema = EquipmentUsageLogCreateSchema()


def _parse_float_arg(name: str) -> float | None:
    raw = request.args.get(name)
    if raw is None or raw == "":
        return None
    try:
        return float(raw)
    except ValueError as exc:
        raise ApiError(f"Invalid numeric value for '{name}'.", status_code=400, code="INVALID_PARAMETER") from exc


@equipment_bp.get("/assets")
@permissions_required("equipment:read")
def list_assets():
    user = get_current_user()
    page, per_page = get_pagination_params()
    owner_only = request.args.get("owner_only", "").lower() in ("1", "true", "yes")
    data = EquipmentCatalogService.list_assets(
        user=user,
        page=page,
        per_page=per_page,
        owner_only=owner_only,
        category=request.args.get("category"),
        availability_status=request.args.get("availability_status"),
        district=request.args.get("district"),
        max_daily_rate=_parse_float_arg("max_daily_rate"),
        search=request.args.get("search"),
    )
    return jsonify({"status": "ok", "data": data}), 200


@equipment_bp.post("/assets")
@permissions_required("equipment:manage")
def create_asset():
    user = get_current_user()
    payload = asset_create_schema.load(request.get_json(silent=True) or {})
    record = EquipmentCatalogService.create_asset(user, payload)
    return jsonify({"status": "ok", "data": record}), 201


@equipment_bp.get("/assets/<int:asset_id>")
@permissions_required("equipment:read")
def get_asset(asset_id: int):
    record = EquipmentCatalogService.get_asset(asset_id)
    return jsonify({"status": "ok", "data": record}), 200


@equipment_bp.put("/assets/<int:asset_id>")
@permissions_required("equipment:manage")
def update_asset(asset_id: int):
    user = get_current_user()
    payload = asset_update_schema.load(request.get_json(silent=True) or {})
    record = EquipmentCatalogService.update_asset(user, asset_id, payload)
    return jsonify({"status": "ok", "data": record}), 200


@equipment_bp.delete("/assets/<int:asset_id>")
@permissions_required("equipment:manage")
def delete_asset(asset_id: int):
    user = get_current_user()
    EquipmentCatalogService.delete_asset(user, asset_id)
    return jsonify({"status": "ok", "message": "Equipment asset deleted successfully."}), 200


@equipment_bp.get("/assets/<int:asset_id>/maintenance")
@permissions_required("equipment:read")
def list_asset_maintenance(asset_id: int):
    page, per_page = get_pagination_params()
    data = EquipmentCatalogService.list_maintenance(asset_id, page, per_page)
    return jsonify({"status": "ok", "data": data}), 200


@equipment_bp.post("/assets/<int:asset_id>/maintenance")
@permissions_required("equipment:manage")
def create_asset_maintenance(asset_id: int):
    user = get_current_user()
    payload = maintenance_schema.load(request.get_json(silent=True) or {})
    data = EquipmentCatalogService.log_maintenance(user, asset_id, payload)
    return jsonify({"status": "ok", "data": data}), 201


def _parse_iso_date(name: str) -> date:
    raw = request.args.get(name)
    if not raw:
        raise ApiError(f"Query parameter '{name}' is required (YYYY-MM-DD).", status_code=400, code="INVALID_PARAMETER")
    try:
        return date.fromisoformat(raw)
    except ValueError as exc:
        raise ApiError(f"Invalid ISO date for '{name}'.", status_code=400, code="INVALID_PARAMETER") from exc


@equipment_bp.get("/assets/<int:asset_id>/availability")
@permissions_required("equipment:read")
def check_asset_availability(asset_id: int):
    start_date = _parse_iso_date("start_date")
    end_date = _parse_iso_date("end_date")
    rate_type = request.args.get("rate_type", "daily")
    planned_hours = _parse_float_arg("planned_hours")
    data = EquipmentBookingService.check_availability(
        asset_id=asset_id,
        start_date=start_date,
        end_date=end_date,
        rate_type=rate_type,
        planned_hours=planned_hours,
    )
    return jsonify({"status": "ok", "data": data}), 200


@equipment_bp.get("/bookings")
@permissions_required("equipment:read")
def list_bookings():
    user = get_current_user()
    page, per_page = get_pagination_params()
    eqp_raw = request.args.get("equipment_id")
    equipment_id = int(eqp_raw) if eqp_raw and eqp_raw.isdigit() else None
    data = EquipmentBookingService.list_bookings(
        user=user,
        page=page,
        per_page=per_page,
        role_view=request.args.get("role_view"),
        status=request.args.get("status"),
        equipment_id=equipment_id,
    )
    return jsonify({"status": "ok", "data": data}), 200


@equipment_bp.post("/bookings")
@permissions_required("equipment:read")
def create_booking():
    user = get_current_user()
    payload = booking_create_schema.load(request.get_json(silent=True) or {})
    data = EquipmentBookingService.create_booking(user, payload)
    return jsonify({"status": "ok", "data": data}), 201


@equipment_bp.get("/bookings/<int:booking_id>")
@permissions_required("equipment:read")
def get_booking(booking_id: int):
    user = get_current_user()
    data = EquipmentBookingService.get_booking(user, booking_id)
    return jsonify({"status": "ok", "data": data}), 200


@equipment_bp.post("/bookings/<int:booking_id>/approve")
@permissions_required("equipment:read")
def approve_booking(booking_id: int):
    user = get_current_user()
    data = EquipmentBookingService.approve_booking(user, booking_id)
    return jsonify({"status": "ok", "data": data}), 200


@equipment_bp.post("/bookings/<int:booking_id>/reject")
@permissions_required("equipment:read")
def reject_booking(booking_id: int):
    user = get_current_user()
    payload = booking_action_schema.load(request.get_json(silent=True) or {})
    data = EquipmentBookingService.reject_booking(user, booking_id, reason=payload.get("reason"))
    return jsonify({"status": "ok", "data": data}), 200


@equipment_bp.post("/bookings/<int:booking_id>/dispatch")
@permissions_required("equipment:read")
def dispatch_booking(booking_id: int):
    user = get_current_user()
    payload = booking_action_schema.load(request.get_json(silent=True) or {})
    data = EquipmentBookingService.dispatch_booking(
        user, booking_id, start_meter_reading=payload.get("start_meter_reading")
    )
    return jsonify({"status": "ok", "data": data}), 200


@equipment_bp.post("/bookings/<int:booking_id>/cancel")
@permissions_required("equipment:read")
def cancel_booking(booking_id: int):
    user = get_current_user()
    payload = booking_action_schema.load(request.get_json(silent=True) or {})
    data = EquipmentBookingService.cancel_booking(user, booking_id, reason=payload.get("reason"))
    return jsonify({"status": "ok", "data": data}), 200


@equipment_bp.post("/bookings/<int:booking_id>/return")
@permissions_required("equipment:read")
def return_and_settle_booking(booking_id: int):
    user = get_current_user()
    payload = return_schema.load(request.get_json(silent=True) or {})
    data = EquipmentBookingService.return_and_settle(user, booking_id, payload)
    return jsonify({"status": "ok", "data": data}), 200


@equipment_bp.get("/settlements")
@permissions_required("equipment:read")
def list_settlements():
    user = get_current_user()
    page, per_page = get_pagination_params()
    data = EquipmentBookingService.list_settlements(user, page, per_page)
    return jsonify({"status": "ok", "data": data}), 200


@equipment_bp.get("/settlements/<int:settlement_id>/invoice.csv")
@permissions_required("equipment:read")
def export_settlement_invoice(settlement_id: int):
    user = get_current_user()
    inv_no, csv_body = EquipmentUsageService.export_settlement_invoice_csv(user, settlement_id)
    return Response(
        csv_body,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={inv_no}_invoice.csv"},
    )


@equipment_bp.post("/bookings/<int:booking_id>/usage-logs")
@permissions_required("equipment:read")
def create_booking_usage_log(booking_id: int):
    user = get_current_user()
    payload = usage_log_schema.load(request.get_json(silent=True) or {})
    data = EquipmentUsageService.record_usage(user, booking_id, payload)
    return jsonify({"status": "ok", "data": data}), 201


@equipment_bp.get("/usage-logs")
@permissions_required("equipment:read")
def list_usage_logs():
    user = get_current_user()
    page, per_page = get_pagination_params()
    eq_raw = request.args.get("equipment_id")
    bk_raw = request.args.get("booking_id")
    data = EquipmentUsageService.list_usage_logs(
        user,
        page,
        per_page,
        equipment_id=int(eq_raw) if eq_raw and eq_raw.isdigit() else None,
        booking_id=int(bk_raw) if bk_raw and bk_raw.isdigit() else None,
    )
    return jsonify({"status": "ok", "data": data}), 200


@equipment_bp.get("/utilization")
@permissions_required("equipment:read")
def equipment_utilization():
    user = get_current_user()
    data = EquipmentUsageService.get_utilization_report(user)
    return jsonify({"status": "ok", "data": data}), 200
