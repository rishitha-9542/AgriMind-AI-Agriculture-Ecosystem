"""Marshmallow schemas for Seed Inventory and Stock Transactions."""

from marshmallow import Schema, fields, validate

from agrimind.common.constants import (
    FERTILIZER_CATEGORIES,
    HAZARD_LEVELS,
    INVENTORY_UNITS,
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
