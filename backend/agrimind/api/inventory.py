"""Inventory, Suppliers & Purchase Orders API Blueprint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.common.errors import ApiError
from agrimind.common.pagination import get_pagination_params
from agrimind.schemas.inventory_schemas import (
    FertilizerItemCreateSchema,
    FertilizerItemUpdateSchema,
    PurchaseOrderCreateSchema,
    SeedItemCreateSchema,
    SeedItemUpdateSchema,
    StockAdjustmentSchema,
    SupplierCreateSchema,
    SupplierUpdateSchema,
)
from agrimind.services.inventory_service import FertilizerInventoryService, SeedInventoryService
from agrimind.services.procurement_service import (
    InventoryAnalyticsService,
    PurchaseOrderService,
    SupplierService,
)

inventory_bp = Blueprint("inventory", __name__)
seed_create_schema = SeedItemCreateSchema()
seed_update_schema = SeedItemUpdateSchema()
fert_create_schema = FertilizerItemCreateSchema()
fert_update_schema = FertilizerItemUpdateSchema()
stock_adjust_schema = StockAdjustmentSchema()
supplier_create_schema = SupplierCreateSchema()
supplier_update_schema = SupplierUpdateSchema()
po_create_schema = PurchaseOrderCreateSchema()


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


@inventory_bp.get("/fertilizers")
@permissions_required("inventory:read")
def list_fertilizers():
    user = get_current_user()
    page, per_page = get_pagination_params()
    data = FertilizerInventoryService.list_fertilizers(
        user=user,
        page=page,
        per_page=per_page,
        farm_id=_parse_int_arg("farm_id"),
        category=request.args.get("category"),
        stock_status=request.args.get("stock_status"),
        hazard_level=request.args.get("hazard_level"),
        search=request.args.get("search"),
    )
    return jsonify({"status": "ok", "data": data}), 200


@inventory_bp.post("/fertilizers")
@permissions_required("inventory:manage")
def create_fertilizer():
    user = get_current_user()
    payload = fert_create_schema.load(request.get_json(silent=True) or {})
    record = FertilizerInventoryService.create_fertilizer(user, payload)
    return jsonify({"status": "ok", "data": record}), 201


@inventory_bp.get("/fertilizers/<int:item_id>")
@permissions_required("inventory:read")
def get_fertilizer(item_id: int):
    user = get_current_user()
    record = FertilizerInventoryService.get_fertilizer(user, item_id)
    return jsonify({"status": "ok", "data": record}), 200


@inventory_bp.put("/fertilizers/<int:item_id>")
@permissions_required("inventory:manage")
def update_fertilizer(item_id: int):
    user = get_current_user()
    payload = fert_update_schema.load(request.get_json(silent=True) or {})
    record = FertilizerInventoryService.update_fertilizer(user, item_id, payload)
    return jsonify({"status": "ok", "data": record}), 200


@inventory_bp.post("/fertilizers/<int:item_id>/adjust")
@permissions_required("inventory:manage")
def adjust_fertilizer_stock(item_id: int):
    user = get_current_user()
    payload = stock_adjust_schema.load(request.get_json(silent=True) or {})
    data = FertilizerInventoryService.adjust_stock(user, item_id, payload)
    return jsonify({"status": "ok", "data": data}), 200


@inventory_bp.get("/fertilizers/<int:item_id>/transactions")
@permissions_required("inventory:read")
def list_fertilizer_transactions(item_id: int):
    user = get_current_user()
    page, per_page = get_pagination_params()
    data = FertilizerInventoryService.list_transactions(user, item_id, page, per_page)
    return jsonify({"status": "ok", "data": data}), 200


@inventory_bp.delete("/fertilizers/<int:item_id>")
@permissions_required("inventory:manage")
def delete_fertilizer(item_id: int):
    user = get_current_user()
    FertilizerInventoryService.delete_fertilizer(user, item_id)
    return jsonify({"status": "ok", "message": "Fertilizer inventory item deleted successfully."}), 200


@inventory_bp.get("/alerts")
@permissions_required("inventory:read")
def get_inventory_alerts():
    user = get_current_user()
    data = FertilizerInventoryService.get_alerts(user, farm_id=_parse_int_arg("farm_id"))
    return jsonify({"status": "ok", "data": data}), 200


@inventory_bp.get("/suppliers")
@permissions_required("inventory:read")
def list_suppliers():
    user = get_current_user()
    page, per_page = get_pagination_params()
    data = SupplierService.list_suppliers(
        user=user,
        page=page,
        per_page=per_page,
        farm_id=_parse_int_arg("farm_id"),
        search=request.args.get("search"),
    )
    return jsonify({"status": "ok", "data": data}), 200


@inventory_bp.post("/suppliers")
@permissions_required("inventory:manage")
def create_supplier():
    user = get_current_user()
    payload = supplier_create_schema.load(request.get_json(silent=True) or {})
    data = SupplierService.create_supplier(user, payload)
    return jsonify({"status": "ok", "data": data}), 201


@inventory_bp.put("/suppliers/<int:supplier_id>")
@permissions_required("inventory:manage")
def update_supplier(supplier_id: int):
    user = get_current_user()
    payload = supplier_update_schema.load(request.get_json(silent=True) or {})
    data = SupplierService.update_supplier(user, supplier_id, payload)
    return jsonify({"status": "ok", "data": data}), 200


@inventory_bp.delete("/suppliers/<int:supplier_id>")
@permissions_required("inventory:manage")
def delete_supplier(supplier_id: int):
    user = get_current_user()
    SupplierService.delete_supplier(user, supplier_id)
    return jsonify({"status": "ok", "message": "Supplier deleted successfully."}), 200


@inventory_bp.get("/purchase-orders")
@permissions_required("inventory:read")
def list_purchase_orders():
    user = get_current_user()
    page, per_page = get_pagination_params()
    data = PurchaseOrderService.list_orders(
        user=user,
        page=page,
        per_page=per_page,
        farm_id=_parse_int_arg("farm_id"),
        supplier_id=_parse_int_arg("supplier_id"),
        status=request.args.get("status"),
    )
    return jsonify({"status": "ok", "data": data}), 200


@inventory_bp.post("/purchase-orders")
@permissions_required("inventory:manage")
def create_purchase_order():
    user = get_current_user()
    payload = po_create_schema.load(request.get_json(silent=True) or {})
    data = PurchaseOrderService.create_order(user, payload)
    return jsonify({"status": "ok", "data": data}), 201


@inventory_bp.get("/purchase-orders/<int:po_id>")
@permissions_required("inventory:read")
def get_purchase_order(po_id: int):
    user = get_current_user()
    data = PurchaseOrderService.get_order(user, po_id)
    return jsonify({"status": "ok", "data": data}), 200


@inventory_bp.post("/purchase-orders/<int:po_id>/submit")
@permissions_required("inventory:manage")
def submit_purchase_order(po_id: int):
    user = get_current_user()
    data = PurchaseOrderService.submit_order(user, po_id)
    return jsonify({"status": "ok", "data": data}), 200


@inventory_bp.post("/purchase-orders/<int:po_id>/receive")
@permissions_required("inventory:manage")
def receive_purchase_order(po_id: int):
    user = get_current_user()
    data = PurchaseOrderService.receive_order(user, po_id)
    return jsonify({"status": "ok", "data": data}), 200


@inventory_bp.post("/purchase-orders/<int:po_id>/cancel")
@permissions_required("inventory:manage")
def cancel_purchase_order(po_id: int):
    user = get_current_user()
    data = PurchaseOrderService.cancel_order(user, po_id)
    return jsonify({"status": "ok", "data": data}), 200


@inventory_bp.get("/analytics")
@permissions_required("inventory:read")
def get_inventory_analytics():
    user = get_current_user()
    data = InventoryAnalyticsService.get_analytics(user, farm_id=_parse_int_arg("farm_id"))
    return jsonify({"status": "ok", "data": data}), 200
