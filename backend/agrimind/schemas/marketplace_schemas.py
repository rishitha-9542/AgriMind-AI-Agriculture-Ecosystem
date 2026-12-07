"""Marshmallow validation schemas for Agricultural Marketplace Catalog."""

from marshmallow import Schema, fields, validate

from agrimind.common.constants import (
    INVENTORY_UNITS,
    LISTING_STATUSES,
    MARKETPLACE_CATEGORIES,
    MARKETPLACE_ORDER_STATUSES,
    PAYMENT_METHODS,
    QUALITY_GRADES,
)


class MarketplaceListingCreateSchema(Schema):
    farm_id = fields.Int(load_default=None, allow_none=True)
    plot_id = fields.Int(load_default=None, allow_none=True)
    title = fields.Str(required=True, validate=validate.Length(min=3, max=150))
    crop_name = fields.Str(required=True, validate=validate.Length(min=2, max=80))
    variety_name = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=100))
    category = fields.Str(load_default="grains", validate=validate.OneOf(MARKETPLACE_CATEGORIES))
    quality_grade = fields.Str(load_default="Grade A", validate=validate.OneOf(QUALITY_GRADES))
    is_organic_certified = fields.Bool(load_default=False)
    moisture_pct = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.0, max=100.0))
    available_quantity = fields.Float(required=True, validate=validate.Range(min=0.5, max=10000000.0))
    min_order_quantity = fields.Float(load_default=1.0, validate=validate.Range(min=0.1, max=100000.0))
    unit = fields.Str(load_default="kg", validate=validate.OneOf(INVENTORY_UNITS))
    price_per_unit = fields.Float(required=True, validate=validate.Range(min=0.1, max=1000000.0))
    harvest_date = fields.Date(load_default=None, allow_none=True)
    available_until = fields.Date(load_default=None, allow_none=True)
    pickup_district = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=80))
    pickup_state = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=80))
    delivery_available = fields.Bool(load_default=True)
    description = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=3000))


class MarketplaceListingUpdateSchema(Schema):
    title = fields.Str(validate=validate.Length(min=3, max=150))
    variety_name = fields.Str(allow_none=True, validate=validate.Length(max=100))
    category = fields.Str(validate=validate.OneOf(MARKETPLACE_CATEGORIES))
    quality_grade = fields.Str(validate=validate.OneOf(QUALITY_GRADES))
    is_organic_certified = fields.Bool()
    available_quantity = fields.Float(validate=validate.Range(min=0.0, max=10000000.0))
    min_order_quantity = fields.Float(validate=validate.Range(min=0.1, max=100000.0))
    price_per_unit = fields.Float(validate=validate.Range(min=0.1, max=1000000.0))
    available_until = fields.Date(allow_none=True)
    delivery_available = fields.Bool()
    status = fields.Str(validate=validate.OneOf(LISTING_STATUSES))
    description = fields.Str(allow_none=True, validate=validate.Length(max=3000))


class MarketplaceOrderLineInputSchema(Schema):
    listing_id = fields.Int(required=True)
    quantity = fields.Float(required=True, validate=validate.Range(min=0.1, max=1000000.0))


class MarketplaceOrderCreateSchema(Schema):
    items = fields.List(fields.Nested(MarketplaceOrderLineInputSchema), required=True, validate=validate.Length(min=1))
    delivery_fee = fields.Float(load_default=0.0, validate=validate.Range(min=0.0, max=100000.0))
    delivery_address = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=1000))
    buyer_notes = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=1000))


class MarketplaceOrderTransitionSchema(Schema):
    status = fields.Str(required=True, validate=validate.OneOf(MARKETPLACE_ORDER_STATUSES))


class MarketplacePaymentCreateSchema(Schema):
    payment_method = fields.Str(load_default="upi", validate=validate.OneOf(PAYMENT_METHODS))
    payment_reference = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=100))
    notes = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=1000))


class MarketplacePayoutSettleSchema(Schema):
    payout_reference = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=100))


class MarketplaceReviewCreateSchema(Schema):
    rating = fields.Int(required=True, validate=validate.Range(min=1, max=5))
    freshness_score = fields.Int(load_default=5, validate=validate.Range(min=1, max=5))
    comment = fields.Str(required=True, validate=validate.Length(min=3, max=2000))


class MarketplaceOfferCreateSchema(Schema):
    requested_quantity = fields.Float(required=True, validate=validate.Range(min=0.1, max=10000000.0))
    offered_price_per_unit = fields.Float(required=True, validate=validate.Range(min=0.1, max=1000000.0))
    buyer_notes = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=1000))


class MarketplaceOfferRespondSchema(Schema):
    action = fields.Str(required=True, validate=validate.OneOf(("accepted", "rejected", "countered")))
    counter_price_per_unit = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.1, max=1000000.0))
    seller_response = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=1000))
    notes = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=1000))
