"""Inventory, Suppliers & Purchase Orders API Blueprint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.common.errors import ApiError
from agrimind.common.pagination import get_pagination_params
from agrimind.schemas.inventory_schemas import (
    SeedItemCreateSchema,
    SeedItemUpdateSchema,
    StockAdjustmentSchema,
)
from agrimind.services.inventory_service import SeedInventoryService

inventory_bp = Blueprint("inventory", __name__)
seed_create_schema = SeedItemCreateSchema()
seed_update_schema = SeedItemUpdateSchema()
stock_adjust_schema = StockAdjustmentSchema()


def _parse_int_arg(name: str) -> int | None:
    raw = request.args.get(name)
    if raw is None or raw == "":
        return None
    if not raw.isdigit():
        raise ApiError(f"Invalid integer value for '{name}'.", status_code=400, code="INVALID_PARAMETER")
    return int(raw)


@inventory_bp.get("/seeds")
@permissions_required("inventory:read")
def list_seeds():
    user = get_current_user()
    page, per_page = get_pagination_params()
    data = SeedInventoryService.list_seeds(
        user=user,
        page=page,
        per_page=per_page,
        farm_id=_parse_int_arg("farm_id"),
        crop_name=request.args.get("crop_name"),
        stock_status=request.args.get("stock_status"),
        search=request.args.get("search"),
    )
    return jsonify({"status": "ok", "data": data}), 200


@inventory_bp.post("/seeds")
@permissions_required("inventory:manage")
def create_seed():
    user = get_current_user()
    payload = seed_create_schema.load(request.get_json(silent=True) or {})
    record = SeedInventoryService.create_seed(user, payload)
    return jsonify({"status": "ok", "data": record}), 201


@inventory_bp.get("/seeds/<int:item_id>")
@permissions_required("inventory:read")
def get_seed(item_id: int):
    user = get_current_user()
    record = SeedInventoryService.get_seed(user, item_id)
    return jsonify({"status": "ok", "data": record}), 200


@inventory_bp.put("/seeds/<int:item_id>")
@permissions_required("inventory:manage")
def update_seed(item_id: int):
    user = get_current_user()
    payload = seed_update_schema.load(request.get_json(silent=True) or {})
    record = SeedInventoryService.update_seed(user, item_id, payload)
    return jsonify({"status": "ok", "data": record}), 200


@inventory_bp.post("/seeds/<int:item_id>/adjust")
@permissions_required("inventory:manage")
def adjust_seed_stock(item_id: int):
    user = get_current_user()
    payload = stock_adjust_schema.load(request.get_json(silent=True) or {})
    data = SeedInventoryService.adjust_stock(user, item_id, payload)
    return jsonify({"status": "ok", "data": data}), 200


@inventory_bp.get("/seeds/<int:item_id>/transactions")
@permissions_required("inventory:read")
def list_seed_transactions(item_id: int):
    user = get_current_user()
    page, per_page = get_pagination_params()
    data = SeedInventoryService.list_transactions(user, item_id, page, per_page)
    return jsonify({"status": "ok", "data": data}), 200


@inventory_bp.delete("/seeds/<int:item_id>")
@permissions_required("inventory:manage")
def delete_seed(item_id: int):
    user = get_current_user()
    SeedInventoryService.delete_seed(user, item_id)
    return jsonify({"status": "ok", "message": "Seed inventory item deleted successfully."}), 200
