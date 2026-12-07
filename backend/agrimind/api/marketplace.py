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
from agrimind.services.marketplace_engagement_service import MarketplaceEngagementService
from agrimind.services.marketplace_order_service import MarketplaceOrderService, MarketplacePaymentService
from agrimind.services.marketplace_service import MarketplaceCatalogService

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
