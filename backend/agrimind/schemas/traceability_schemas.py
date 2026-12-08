"""Marshmallow validation schemas for Phase 6 Warehouse Storage & Supply-Chain Traceability."""

from marshmallow import Schema, fields, validate

STORAGE_MODES = ("cold_room", "ambient_silo", "controlled_atmosphere", "hermetic_bag")
TRACE_STAGES = ("harvested", "lab_graded", "stored", "packed", "dispatched", "verified_retail")


class WarehouseLotCreateSchema(Schema):
    farm_id = fields.Int(required=True, validate=validate.Range(min=1))
    plot_id = fields.Int(load_default=None, allow_none=True, validate=validate.Range(min=1))
    listing_id = fields.Int(load_default=None, allow_none=True, validate=validate.Range(min=1))
    warehouse_name = fields.Str(required=True, validate=validate.Length(min=2, max=140))
    crop_name = fields.Str(required=True, validate=validate.Length(min=2, max=100))
    variety = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=100))
    storage_mode = fields.Str(load_default="cold_room", validate=validate.OneOf(STORAGE_MODES))
    quantity_kg = fields.Float(required=True, validate=validate.Range(min=1, max=10000000))
    target_temp_c = fields.Float(load_default=4.0, validate=validate.Range(min=-25, max=40))
    current_temp_c = fields.Float(load_default=4.0, validate=validate.Range(min=-25, max=45))
    humidity_pct = fields.Float(load_default=65.0, validate=validate.Range(min=5, max=100))
    moisture_pct = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=1, max=90))
    stored_at = fields.Date(required=True)
    best_before_date = fields.Date(load_default=None, allow_none=True)


class TraceabilityEventCreateSchema(Schema):
    event_stage = fields.Str(required=True, validate=validate.OneOf(TRACE_STAGES))
    location_name = fields.Str(required=True, validate=validate.Length(min=2, max=140))
    temperature_c = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=-30, max=55))
    notes = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=300))
