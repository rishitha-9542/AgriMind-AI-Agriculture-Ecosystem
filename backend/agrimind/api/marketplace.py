"""Agricultural Marketplace API Blueprint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.common.errors import ApiError
from agrimind.common.pagination import get_pagination_params
from agrimind.schemas.marketplace_schemas import (
    MarketplaceListingCreateSchema,
    MarketplaceListingUpdateSchema,
    MarketplaceOrderCreateSchema,
    MarketplaceOrderTransitionSchema,
    MarketplacePaymentCreateSchema,
    MarketplacePayoutSettleSchema,
    MarketplaceOfferCreateSchema,
    MarketplaceOfferRespondSchema,
    MarketplaceReviewCreateSchema,
)
from agrimind.schemas.traceability_schemas import TraceabilityEventCreateSchema, WarehouseLotCreateSchema
from agrimind.schemas.supply_contracts_schemas import (
    CooperativePoolCreateSchema,
    ForwardContractCreateSchema,
    MandiBenchmarkCreateSchema,
)
from agrimind.services.marketplace_engagement_service import MarketplaceEngagementService
from agrimind.services.marketplace_order_service import MarketplaceOrderService, MarketplacePaymentService
from agrimind.services.marketplace_service import MarketplaceCatalogService
from agrimind.services.supply_contracts_service import SupplyContractsService
from agrimind.services.traceability_service import TraceabilityService

marketplace_bp = Blueprint("marketplace", __name__)
listing_create_schema = MarketplaceListingCreateSchema()
listing_update_schema = MarketplaceListingUpdateSchema()
order_create_schema = MarketplaceOrderCreateSchema()
order_transition_schema = MarketplaceOrderTransitionSchema()
payment_create_schema = MarketplacePaymentCreateSchema()
payout_settle_schema = MarketplacePayoutSettleSchema()
review_create_schema = MarketplaceReviewCreateSchema()
offer_create_schema = MarketplaceOfferCreateSchema()
offer_respond_schema = MarketplaceOfferRespondSchema()
lot_create_schema = WarehouseLotCreateSchema()
trace_event_schema = TraceabilityEventCreateSchema()
contract_create_schema = ForwardContractCreateSchema()
pool_create_schema = CooperativePoolCreateSchema()
mandi_create_schema = MandiBenchmarkCreateSchema()


def _parse_float_arg(name: str) -> float | None:
    raw = request.args.get(name)
    if raw is None or raw == "":
        return None
    try:
        return float(raw)
    except ValueError as exc:
        raise ApiError(f"Invalid numeric value for '{name}'.", status_code=400, code="INVALID_PARAMETER") from exc


@marketplace_bp.get("/listings")
@permissions_required("marketplace:read")
def list_marketplace_listings():
    user = get_current_user()
    page, per_page = get_pagination_params()
    data = MarketplaceCatalogService.list_listings(
        user=user,
        page=page,
        per_page=per_page,
        seller_only=request.args.get("seller_only", "").lower() in ("1", "true", "yes"),
        category=request.args.get("category"),
        crop_name=request.args.get("crop_name"),
        district=request.args.get("district"),
        organic_only=request.args.get("organic_only", "").lower() in ("1", "true", "yes"),
        max_price=_parse_float_arg("max_price"),
        status=request.args.get("status"),
        search=request.args.get("search"),
    )
    return jsonify({"status": "ok", "data": data}), 200


@marketplace_bp.post("/listings")
@permissions_required("marketplace:sell")
def create_marketplace_listing():
    user = get_current_user()
    payload = listing_create_schema.load(request.get_json(silent=True) or {})
    record = MarketplaceCatalogService.create_listing(user, payload)
    return jsonify({"status": "ok", "data": record}), 201


@marketplace_bp.get("/listings/<int:listing_id>")
@permissions_required("marketplace:read")
def get_marketplace_listing(listing_id: int):
    record = MarketplaceCatalogService.get_listing(listing_id)
    return jsonify({"status": "ok", "data": record}), 200


@marketplace_bp.put("/listings/<int:listing_id>")
@permissions_required("marketplace:sell")
def update_marketplace_listing(listing_id: int):
    user = get_current_user()
    payload = listing_update_schema.load(request.get_json(silent=True) or {})
    record = MarketplaceCatalogService.update_listing(user, listing_id, payload)
    return jsonify({"status": "ok", "data": record}), 200


@marketplace_bp.delete("/listings/<int:listing_id>")
@permissions_required("marketplace:sell")
def delete_marketplace_listing(listing_id: int):
    user = get_current_user()
    MarketplaceCatalogService.delete_listing(user, listing_id)
    return jsonify({"status": "ok", "message": "Marketplace listing deleted successfully."}), 200


@marketplace_bp.get("/orders")
@permissions_required("marketplace:read")
def list_marketplace_orders():
    user = get_current_user()
    page, per_page = get_pagination_params()
    data = MarketplaceOrderService.list_orders(
        user=user,
        page=page,
        per_page=per_page,
        role_view=request.args.get("role_view"),
        status=request.args.get("status"),
    )
    return jsonify({"status": "ok", "data": data}), 200


@marketplace_bp.post("/orders")
@permissions_required("marketplace:buy")
def create_marketplace_order():
    user = get_current_user()
    payload = order_create_schema.load(request.get_json(silent=True) or {})
    data = MarketplaceOrderService.create_order(user, payload)
    return jsonify({"status": "ok", "data": data}), 201


@marketplace_bp.get("/orders/<int:order_id>")
@permissions_required("marketplace:read")
def get_marketplace_order(order_id: int):
    user = get_current_user()
    data = MarketplaceOrderService.get_order(user, order_id)
    return jsonify({"status": "ok", "data": data}), 200


@marketplace_bp.post("/orders/<int:order_id>/transition")
@permissions_required("marketplace:read")
def transition_marketplace_order(order_id: int):
    user = get_current_user()
    payload = order_transition_schema.load(request.get_json(silent=True) or {})
    data = MarketplaceOrderService.transition_order(user, order_id, payload["status"])
    return jsonify({"status": "ok", "data": data}), 200


@marketplace_bp.post("/orders/<int:order_id>/pay")
@permissions_required("marketplace:buy")
def pay_marketplace_order(order_id: int):
    user = get_current_user()
    payload = payment_create_schema.load(request.get_json(silent=True) or {})
    data = MarketplacePaymentService.pay_order(user, order_id, payload)
    return jsonify({"status": "ok", "data": data}), 201


@marketplace_bp.get("/payments")
@permissions_required("marketplace:read")
def list_marketplace_payments():
    user = get_current_user()
    page, per_page = get_pagination_params()
    data = MarketplacePaymentService.list_payments(
        user=user, page=page, per_page=per_page, payment_status=request.args.get("payment_status")
    )
    return jsonify({"status": "ok", "data": data}), 200


@marketplace_bp.post("/payments/<int:payment_id>/settle")
@permissions_required("marketplace:read")
def settle_marketplace_payout(payment_id: int):
    user = get_current_user()
    payload = payout_settle_schema.load(request.get_json(silent=True) or {})
    data = MarketplacePaymentService.settle_farmer_payout(user, payment_id, payload)
    return jsonify({"status": "ok", "data": data}), 200


@marketplace_bp.get("/invoices")
@permissions_required("marketplace:read")
def list_marketplace_tax_invoices():
    from agrimind.services.marketplace_invoice_service import MarketplaceInvoiceService

    user = get_current_user()
    raw_order = request.args.get("order_id")
    order_id = int(raw_order) if raw_order and raw_order.isdigit() else None
    items = MarketplaceInvoiceService.list_invoices(user, order_id=order_id)
    return jsonify({"status": "ok", "data": {"items": items}}), 200


@marketplace_bp.post("/orders/<int:order_id>/invoice")
@permissions_required("marketplace:read")
def generate_marketplace_tax_invoice(order_id: int):
    from marshmallow import Schema, fields, validate
    from agrimind.services.marketplace_invoice_service import MarketplaceInvoiceService

    class TaxInvoiceSchema(Schema):
        supply_type = fields.Str(
            load_default="intra_state",
            validate=validate.OneOf(["intra_state", "inter_state"]),
        )
        gst_rate_pct = fields.Float(load_default=None, allow_none=True)
        hsn_code = fields.Str(load_default=None, allow_none=True, validate=validate.Length(min=2, max=20))
        seller_gstin = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=20))
        buyer_gstin = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=20))

    user = get_current_user()
    payload = TaxInvoiceSchema().load(request.get_json(silent=True) or {})
    record = MarketplaceInvoiceService.generate_order_invoice(user, order_id, payload)
    return jsonify({"status": "ok", "data": record}), 201


@marketplace_bp.get("/listings/<int:listing_id>/reviews")
@permissions_required("marketplace:read")
def list_listing_reviews(listing_id: int):
    data = MarketplaceEngagementService.list_reviews(listing_id)
    return jsonify({"status": "ok", "data": data}), 200


@marketplace_bp.post("/listings/<int:listing_id>/reviews")
@permissions_required("marketplace:buy")
def add_listing_review(listing_id: int):
    user = get_current_user()
    payload = review_create_schema.load(request.get_json(silent=True) or {})
    data = MarketplaceEngagementService.add_review(user, listing_id, payload)
    return jsonify({"status": "ok", "data": data}), 201


@marketplace_bp.get("/offers")
@permissions_required("marketplace:read")
def list_marketplace_offers():
    user = get_current_user()
    page, per_page = get_pagination_params()
    data = MarketplaceEngagementService.list_offers(user, page, per_page, status=request.args.get("status"))
    return jsonify({"status": "ok", "data": data}), 200


@marketplace_bp.post("/listings/<int:listing_id>/offers")
@permissions_required("marketplace:buy")
def create_marketplace_offer(listing_id: int):
    user = get_current_user()
    payload = offer_create_schema.load(request.get_json(silent=True) or {})
    data = MarketplaceEngagementService.create_offer(user, listing_id, payload)
    return jsonify({"status": "ok", "data": data}), 201


@marketplace_bp.post("/offers/<int:offer_id>/respond")
@permissions_required("marketplace:sell")
def respond_marketplace_offer(offer_id: int):
    user = get_current_user()
    payload = offer_respond_schema.load(request.get_json(silent=True) or {})
    data = MarketplaceEngagementService.respond_offer(user, offer_id, payload)
    return jsonify({"status": "ok", "data": data}), 200


@marketplace_bp.get("/storage-lots")
@permissions_required("marketplace:read")
def list_warehouse_lots():
    user = get_current_user()
    raw_farm = request.args.get("farm_id")
    farm_id = int(raw_farm) if raw_farm and raw_farm.isdigit() else None
    items = TraceabilityService.list_lots(user, farm_id=farm_id)
    return jsonify({"status": "ok", "data": {"items": items}}), 200


@marketplace_bp.post("/storage-lots")
@permissions_required("marketplace:sell")
def create_warehouse_lot():
    user = get_current_user()
    payload = lot_create_schema.load(request.get_json(silent=True) or {})
    record = TraceabilityService.create_lot(user, payload)
    return jsonify({"status": "ok", "data": record}), 201


@marketplace_bp.post("/storage-lots/<int:lot_id>/events")
@permissions_required("marketplace:sell")
def add_traceability_event(lot_id: int):
    user = get_current_user()
    payload = trace_event_schema.load(request.get_json(silent=True) or {})
    record = TraceabilityService.record_event(user, lot_id, payload)
    return jsonify({"status": "ok", "data": record}), 201


@marketplace_bp.get("/traceability/passport/<string:batch_code>")
@permissions_required("marketplace:read")
def verify_traceability_passport(batch_code: str):
    data = TraceabilityService.verify_passport(batch_code)
    return jsonify({"status": "ok", "data": data}), 200


@marketplace_bp.get("/contracts")
@permissions_required("marketplace:read")
def list_forward_contracts():
    items = SupplyContractsService.list_contracts(
        crop_name=request.args.get("crop_name"), status=request.args.get("status")
    )
    return jsonify({"status": "ok", "data": {"items": items}}), 200


@marketplace_bp.post("/contracts")
@permissions_required("marketplace:buy")
def create_forward_contract():
    user = get_current_user()
    payload = contract_create_schema.load(request.get_json(silent=True) or {})
    record = SupplyContractsService.create_contract(user, payload)
    return jsonify({"status": "ok", "data": record}), 201


@marketplace_bp.post("/contracts/<int:contract_id>/accept")
@permissions_required("marketplace:sell")
def accept_forward_contract(contract_id: int):
    user = get_current_user()
    body = request.get_json(silent=True) or {}
    farm_id = body.get("farm_id")
    if not isinstance(farm_id, int) or farm_id < 1:
        raise ApiError("Valid farm_id is required.", status_code=400, code="INVALID_FARM")
    record = SupplyContractsService.accept_contract(user, contract_id, farm_id)
    return jsonify({"status": "ok", "data": record}), 200


@marketplace_bp.post("/contracts/<int:contract_id>/fulfill")
@permissions_required("marketplace:sell")
def fulfill_forward_contract(contract_id: int):
    user = get_current_user()
    body = request.get_json(silent=True) or {}
    qty = float(body.get("delivered_quantity_kg", 0))
    record = SupplyContractsService.fulfill_contract(user, contract_id, qty)
    return jsonify({"status": "ok", "data": record}), 200


@marketplace_bp.get("/pools")
@permissions_required("marketplace:read")
def list_coop_pools():
    items = SupplyContractsService.list_pools(district=request.args.get("district"))
    return jsonify({"status": "ok", "data": {"items": items}}), 200


@marketplace_bp.post("/pools")
@permissions_required("marketplace:sell")
def create_coop_pool():
    user = get_current_user()
    payload = pool_create_schema.load(request.get_json(silent=True) or {})
    record = SupplyContractsService.create_pool(user, payload)
    return jsonify({"status": "ok", "data": record}), 201


@marketplace_bp.get("/pools/settlements")
@permissions_required("marketplace:read")
def list_coop_pool_settlements():
    raw_pool = request.args.get("pool_id")
    pool_id = int(raw_pool) if raw_pool and raw_pool.isdigit() else None
    items = SupplyContractsService.list_pool_settlements(pool_id=pool_id)
    return jsonify({"status": "ok", "data": {"items": items}}), 200


@marketplace_bp.post("/pools/<int:pool_id>/settle")
@permissions_required("marketplace:sell")
def settle_coop_pool(pool_id: int):
    from marshmallow import Schema, fields, validate

    class PoolSettleSchema(Schema):
        buyer_name = fields.Str(required=True, validate=validate.Length(min=2, max=160))
        final_price_per_kg = fields.Float(required=True)
        commission_pct = fields.Float(load_default=2.5)

    user = get_current_user()
    payload = PoolSettleSchema().load(request.get_json(silent=True) or {})
    record = SupplyContractsService.settle_pool(
        user=user,
        pool_id=pool_id,
        buyer_name=payload["buyer_name"],
        final_price_per_kg=payload["final_price_per_kg"],
        commission_pct=payload["commission_pct"],
    )
    return jsonify({"status": "ok", "data": record}), 201


@marketplace_bp.post("/pools/<int:pool_id>/pledge")
@permissions_required("marketplace:sell")
def pledge_coop_pool(pool_id: int):
    user = get_current_user()
    body = request.get_json(silent=True) or {}
    farm_id = body.get("farm_id")
    qty = float(body.get("quantity_kg", 0))
    if not isinstance(farm_id, int) or farm_id < 1:
        raise ApiError("Valid farm_id is required.", status_code=400, code="INVALID_FARM")
    record = SupplyContractsService.pledge_to_pool(user, pool_id, farm_id, qty)
    return jsonify({"status": "ok", "data": record}), 200


@marketplace_bp.get("/mandi-benchmarks")
@permissions_required("marketplace:read")
def list_mandi_benchmarks():
    items = SupplyContractsService.list_benchmarks(crop_name=request.args.get("crop_name"))
    return jsonify({"status": "ok", "data": {"items": items}}), 200


@marketplace_bp.post("/mandi-benchmarks")
@permissions_required("marketplace:sell")
def create_mandi_benchmark():
    user = get_current_user()
    payload = mandi_create_schema.load(request.get_json(silent=True) or {})
    record = SupplyContractsService.add_benchmark(user, payload)
    return jsonify({"status": "ok", "data": record}), 201


@marketplace_bp.get("/mandi-benchmarks/parity")
@permissions_required("marketplace:read")
def get_mandi_parity():
    crop = request.args.get("crop_name", "")
    price = _parse_float_arg("offered_price_per_kg")
    if not crop or price is None:
        raise ApiError("crop_name and offered_price_per_kg are required.", status_code=400, code="INVALID_PARAMS")
    data = SupplyContractsService.get_contract_parity(crop, price)
    return jsonify({"status": "ok", "data": data}), 200


@marketplace_bp.get("/mandi/volatility")
@permissions_required("marketplace:read")
def get_mandi_volatility():
    crop = (request.args.get("crop_name") or "").strip()
    if not crop:
        raise ApiError("crop_name is required.", status_code=400, code="INVALID_PARAMS")
    data = SupplyContractsService.get_mandi_volatility_analytics(crop)
    return jsonify({"status": "ok", "data": data}), 200
