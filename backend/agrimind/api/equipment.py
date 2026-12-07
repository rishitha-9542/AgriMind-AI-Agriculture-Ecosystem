"""Equipment Rental API Blueprint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.common.errors import ApiError
from agrimind.common.pagination import get_pagination_params
from agrimind.schemas.equipment_schemas import (
    EquipmentCreateSchema,
    EquipmentMaintenanceSchema,
    EquipmentUpdateSchema,
)
from agrimind.services.equipment_service import EquipmentCatalogService

equipment_bp = Blueprint("equipment", __name__)
asset_create_schema = EquipmentCreateSchema()
asset_update_schema = EquipmentUpdateSchema()
maintenance_schema = EquipmentMaintenanceSchema()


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
