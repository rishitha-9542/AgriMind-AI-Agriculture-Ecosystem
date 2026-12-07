"""Marshmallow validation schemas for Equipment Rental Catalog & Maintenance."""

from marshmallow import Schema, fields, validate

from agrimind.common.constants import (
    BOOKING_RATE_TYPES,
    EQUIPMENT_CATEGORIES,
    EQUIPMENT_CONDITIONS,
    EQUIPMENT_STATUSES,
    PAYMENT_METHODS,
)


class EquipmentCreateSchema(Schema):
    farm_id = fields.Int(load_default=None, allow_none=True)
    asset_code = fields.Str(load_default=None, allow_none=True, validate=validate.Length(min=3, max=50))
    name = fields.Str(required=True, validate=validate.Length(min=2, max=140))
    category = fields.Str(load_default="tractor", validate=validate.OneOf(EQUIPMENT_CATEGORIES))
    brand = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=80))
    model_number = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=80))
    manufacturing_year = fields.Int(load_default=None, allow_none=True, validate=validate.Range(min=1970, max=2030))
    horsepower = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.5, max=1000.0))
    fuel_type = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=40))
    serial_number = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=80))
    hourly_rate = fields.Float(required=True, validate=validate.Range(min=1.0, max=100000.0))
    daily_rate = fields.Float(required=True, validate=validate.Range(min=1.0, max=500000.0))
    security_deposit = fields.Float(load_default=0.0, validate=validate.Range(min=0.0, max=5000000.0))
    condition = fields.Str(load_default="good", validate=validate.OneOf(EQUIPMENT_CONDITIONS))
    availability_status = fields.Str(load_default="available", validate=validate.OneOf(EQUIPMENT_STATUSES))
    location_district = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=80))
    location_state = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=80))
    hour_meter_reading = fields.Float(load_default=0.0, validate=validate.Range(min=0.0, max=500000.0))
    operator_included = fields.Bool(load_default=False)
    description = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=3000))


class EquipmentUpdateSchema(Schema):
    name = fields.Str(validate=validate.Length(min=2, max=140))
    category = fields.Str(validate=validate.OneOf(EQUIPMENT_CATEGORIES))
    brand = fields.Str(allow_none=True, validate=validate.Length(max=80))
    model_number = fields.Str(allow_none=True, validate=validate.Length(max=80))
    hourly_rate = fields.Float(validate=validate.Range(min=1.0, max=100000.0))
    daily_rate = fields.Float(validate=validate.Range(min=1.0, max=500000.0))
    security_deposit = fields.Float(validate=validate.Range(min=0.0, max=5000000.0))
    condition = fields.Str(validate=validate.OneOf(EQUIPMENT_CONDITIONS))
    availability_status = fields.Str(validate=validate.OneOf(EQUIPMENT_STATUSES))
    location_district = fields.Str(allow_none=True, validate=validate.Length(max=80))
    location_state = fields.Str(allow_none=True, validate=validate.Length(max=80))
    hour_meter_reading = fields.Float(validate=validate.Range(min=0.0, max=500000.0))
    operator_included = fields.Bool()
    description = fields.Str(allow_none=True, validate=validate.Length(max=3000))


class EquipmentMaintenanceSchema(Schema):
    service_date = fields.Date(required=True)
    service_type = fields.Str(required=True, validate=validate.Length(min=2, max=60))
    cost_amount = fields.Float(load_default=0.0, validate=validate.Range(min=0.0, max=5000000.0))
    meter_reading_at_service = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.0, max=500000.0))
    new_condition = fields.Str(load_default=None, allow_none=True, validate=validate.OneOf(EQUIPMENT_CONDITIONS))
    new_availability_status = fields.Str(load_default=None, allow_none=True, validate=validate.OneOf(EQUIPMENT_STATUSES))
    next_service_due_hours = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.0, max=500000.0))
    notes = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=2000))


class EquipmentBookingCreateSchema(Schema):
    equipment_id = fields.Int(required=True)
    farm_id = fields.Int(load_default=None, allow_none=True)
    plot_id = fields.Int(load_default=None, allow_none=True)
    rate_type = fields.Str(load_default="daily", validate=validate.OneOf(BOOKING_RATE_TYPES))
    start_date = fields.Date(required=True)
    end_date = fields.Date(required=True)
    planned_hours = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=1.0, max=1000.0))
    operator_requested = fields.Bool(load_default=False)
    purpose_notes = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=2000))


class EquipmentBookingActionSchema(Schema):
    reason = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=1000))
    start_meter_reading = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.0, max=500000.0))


class EquipmentReturnSchema(Schema):
    return_date = fields.Date(load_default=None, allow_none=True)
    end_meter_reading = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.0, max=500000.0))
    damage_fee = fields.Float(load_default=0.0, validate=validate.Range(min=0.0, max=5000000.0))
    deposit_collected = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.0, max=5000000.0))
    amount_paid = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.0, max=10000000.0))
    payment_method = fields.Str(load_default="upi", validate=validate.OneOf(PAYMENT_METHODS))
    payment_reference = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=100))
    return_condition = fields.Str(load_default="good", validate=validate.OneOf(EQUIPMENT_CONDITIONS))
    inspection_notes = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=2000))


class EquipmentUsageLogCreateSchema(Schema):
    work_date = fields.Date(required=True)
    operator_name = fields.Str(required=True, validate=validate.Length(min=2, max=120))
    hours_operated = fields.Float(required=True, validate=validate.Range(min=0.25, max=24.0))
    acres_covered = fields.Float(load_default=0.0, validate=validate.Range(min=0.0, max=2000.0))
    fuel_consumed_liters = fields.Float(load_default=0.0, validate=validate.Range(min=0.0, max=2000.0))
    start_meter = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.0, max=500000.0))
    end_meter = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.0, max=500000.0))
    task_notes = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=2000))
