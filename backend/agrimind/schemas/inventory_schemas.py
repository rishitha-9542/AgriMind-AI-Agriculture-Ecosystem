"""Marshmallow schemas for Seed Inventory and Stock Transactions."""

from marshmallow import Schema, fields, validate

from agrimind.common.constants import (
    FERTILIZER_CATEGORIES,
    HAZARD_LEVELS,
    INVENTORY_UNITS,
    PO_ITEM_TYPES,
    STOCK_TX_TYPES,
)


class SeedItemCreateSchema(Schema):
    farm_id = fields.Int(required=True)
    sku_code = fields.Str(load_default=None, allow_none=True, validate=validate.Length(min=3, max=50))
    crop_name = fields.Str(required=True, validate=validate.Length(min=2, max=80))
    variety_name = fields.Str(required=True, validate=validate.Length(min=2, max=100))
    batch_number = fields.Str(required=True, validate=validate.Length(min=2, max=60))
    quantity_on_hand = fields.Float(load_default=0.0, validate=validate.Range(min=0.0, max=1000000.0))
    unit = fields.Str(load_default="kg", validate=validate.OneOf(INVENTORY_UNITS))
    reorder_level = fields.Float(load_default=10.0, validate=validate.Range(min=0.0, max=100000.0))
    unit_cost = fields.Float(load_default=0.0, validate=validate.Range(min=0.0, max=1000000.0))
    germination_rate_pct = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.0, max=100.0))
    is_treated = fields.Bool(load_default=False)
    treatment_chemical = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=120))
    expiry_date = fields.Date(load_default=None, allow_none=True)
    storage_location = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=120))
    notes = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=2000))


class SeedItemUpdateSchema(Schema):
    crop_name = fields.Str(validate=validate.Length(min=2, max=80))
    variety_name = fields.Str(validate=validate.Length(min=2, max=100))
    batch_number = fields.Str(validate=validate.Length(min=2, max=60))
    unit = fields.Str(validate=validate.OneOf(INVENTORY_UNITS))
    reorder_level = fields.Float(validate=validate.Range(min=0.0, max=100000.0))
    unit_cost = fields.Float(validate=validate.Range(min=0.0, max=1000000.0))
    germination_rate_pct = fields.Float(allow_none=True, validate=validate.Range(min=0.0, max=100.0))
    is_treated = fields.Bool()
    treatment_chemical = fields.Str(allow_none=True, validate=validate.Length(max=120))
    expiry_date = fields.Date(allow_none=True)
    storage_location = fields.Str(allow_none=True, validate=validate.Length(max=120))
    notes = fields.Str(allow_none=True, validate=validate.Length(max=2000))


class StockAdjustmentSchema(Schema):
    transaction_type = fields.Str(required=True, validate=validate.OneOf(STOCK_TX_TYPES))
    quantity = fields.Float(required=True, validate=validate.Range(min=0.01, max=1000000.0))
    plot_id = fields.Int(load_default=None, allow_none=True)
    transaction_date = fields.Date(load_default=None, allow_none=True)
    application_rate_kg_ha = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.01, max=10000.0))
    notes = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=1000))


class FertilizerItemCreateSchema(Schema):
    farm_id = fields.Int(required=True)
    sku_code = fields.Str(load_default=None, allow_none=True, validate=validate.Length(min=3, max=50))
    product_name = fields.Str(required=True, validate=validate.Length(min=2, max=120))
    category = fields.Str(load_default="npk_complex", validate=validate.OneOf(FERTILIZER_CATEGORIES))
    npk_ratio = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=30))
    manufacturer = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=100))
    batch_number = fields.Str(required=True, validate=validate.Length(min=2, max=60))
    quantity_on_hand = fields.Float(load_default=0.0, validate=validate.Range(min=0.0, max=1000000.0))
    unit = fields.Str(load_default="kg", validate=validate.OneOf(INVENTORY_UNITS))
    reorder_level = fields.Float(load_default=20.0, validate=validate.Range(min=0.0, max=100000.0))
    unit_cost = fields.Float(load_default=0.0, validate=validate.Range(min=0.0, max=1000000.0))
    hazard_level = fields.Str(load_default="caution", validate=validate.OneOf(HAZARD_LEVELS))
    storage_requirements = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=200))
    expiry_date = fields.Date(load_default=None, allow_none=True)
    notes = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=2000))


class FertilizerItemUpdateSchema(Schema):
    product_name = fields.Str(validate=validate.Length(min=2, max=120))
    category = fields.Str(validate=validate.OneOf(FERTILIZER_CATEGORIES))
    npk_ratio = fields.Str(allow_none=True, validate=validate.Length(max=30))
    manufacturer = fields.Str(allow_none=True, validate=validate.Length(max=100))
    batch_number = fields.Str(validate=validate.Length(min=2, max=60))
    unit = fields.Str(validate=validate.OneOf(INVENTORY_UNITS))
    reorder_level = fields.Float(validate=validate.Range(min=0.0, max=100000.0))
    unit_cost = fields.Float(validate=validate.Range(min=0.0, max=1000000.0))
    hazard_level = fields.Str(validate=validate.OneOf(HAZARD_LEVELS))
    storage_requirements = fields.Str(allow_none=True, validate=validate.Length(max=200))
    expiry_date = fields.Date(allow_none=True)
    notes = fields.Str(allow_none=True, validate=validate.Length(max=2000))


class SupplierCreateSchema(Schema):
    farm_id = fields.Int(required=True)
    name = fields.Str(required=True, validate=validate.Length(min=2, max=150))
    contact_person = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=120))
    phone = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=40))
    email = fields.Email(load_default=None, allow_none=True)
    address = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=500))
    supply_categories = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=150))
    rating = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=1.0, max=5.0))


class SupplierUpdateSchema(Schema):
    name = fields.Str(validate=validate.Length(min=2, max=150))
    contact_person = fields.Str(allow_none=True, validate=validate.Length(max=120))
    phone = fields.Str(allow_none=True, validate=validate.Length(max=40))
    email = fields.Email(allow_none=True)
    address = fields.Str(allow_none=True, validate=validate.Length(max=500))
    supply_categories = fields.Str(allow_none=True, validate=validate.Length(max=150))
    rating = fields.Float(allow_none=True, validate=validate.Range(min=1.0, max=5.0))
    is_active = fields.Bool()


class PurchaseOrderLineSchema(Schema):
    item_type = fields.Str(required=True, validate=validate.OneOf(PO_ITEM_TYPES))
    seed_item_id = fields.Int(load_default=None, allow_none=True)
    fertilizer_item_id = fields.Int(load_default=None, allow_none=True)
    item_name = fields.Str(required=True, validate=validate.Length(min=2, max=150))
    quantity = fields.Float(required=True, validate=validate.Range(min=0.01, max=1000000.0))
    unit = fields.Str(load_default="kg", validate=validate.OneOf(INVENTORY_UNITS))
    unit_price = fields.Float(required=True, validate=validate.Range(min=0.0, max=1000000.0))


class PurchaseOrderCreateSchema(Schema):
    farm_id = fields.Int(required=True)
    supplier_id = fields.Int(required=True)
    order_date = fields.Date(required=True)
    expected_delivery_date = fields.Date(load_default=None, allow_none=True)
    notes = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=2000))
    items = fields.List(fields.Nested(PurchaseOrderLineSchema), required=True, validate=validate.Length(min=1))
