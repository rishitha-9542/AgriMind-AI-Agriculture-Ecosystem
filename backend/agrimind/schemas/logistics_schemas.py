"""Marshmallow validation schemas for Agricultural Logistics fleet and shipment tracking."""

from marshmallow import Schema, fields, validate

from agrimind.common.constants import SHIPMENT_STATUSES, VEHICLE_STATUSES, VEHICLE_TYPES


class VehicleCreateSchema(Schema):
    registration_number = fields.Str(required=True, validate=validate.Length(min=3, max=40))
    vehicle_type = fields.Str(load_default="mini_truck", validate=validate.OneOf(VEHICLE_TYPES))
    capacity_kg = fields.Float(required=True, validate=validate.Range(min=50, max=100000))
    is_refrigerated = fields.Bool(load_default=False)
    driver_name = fields.Str(required=True, validate=validate.Length(min=2, max=120))
    driver_phone = fields.Str(allow_none=True, validate=validate.Length(max=40))
    base_district = fields.Str(allow_none=True, validate=validate.Length(max=80))
    rate_per_km = fields.Float(load_default=18.0, validate=validate.Range(min=1.0, max=5000.0))


class VehicleUpdateSchema(Schema):
    status = fields.Str(validate=validate.OneOf(VEHICLE_STATUSES))
    driver_name = fields.Str(validate=validate.Length(min=2, max=120))
    driver_phone = fields.Str(allow_none=True, validate=validate.Length(max=40))
    rate_per_km = fields.Float(validate=validate.Range(min=1.0, max=5000.0))


class ShipmentCreateSchema(Schema):
    vehicle_id = fields.Int(allow_none=True)
    order_id = fields.Int(allow_none=True)
    farm_id = fields.Int(allow_none=True)
    origin_location = fields.Str(required=True, validate=validate.Length(min=2, max=180))
    destination_location = fields.Str(required=True, validate=validate.Length(min=2, max=180))
    cargo_description = fields.Str(required=True, validate=validate.Length(min=2, max=180))
    cargo_weight_kg = fields.Float(required=True, validate=validate.Range(min=1.0, max=100000.0))
    distance_km = fields.Float(load_default=10.0, validate=validate.Range(min=0.5, max=20000.0))
    requires_cold_chain = fields.Bool(load_default=False)
    target_temp_c = fields.Float(allow_none=True, validate=validate.Range(min=-30.0, max=40.0))
    scheduled_pickup_at = fields.DateTime(required=True)
    expected_delivery_at = fields.DateTime(allow_none=True)
    notes = fields.Str(allow_none=True)


class CheckpointCreateSchema(Schema):
    location_name = fields.Str(required=True, validate=validate.Length(min=2, max=160))
    latitude = fields.Float(allow_none=True, validate=validate.Range(min=-90.0, max=90.0))
    longitude = fields.Float(allow_none=True, validate=validate.Range(min=-180.0, max=180.0))
    checkpoint_status = fields.Str(required=True, validate=validate.OneOf(SHIPMENT_STATUSES))
    temperature_c = fields.Float(allow_none=True, validate=validate.Range(min=-40.0, max=60.0))
    notes = fields.Str(allow_none=True)
    recorded_at = fields.DateTime(allow_none=True)
