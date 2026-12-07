"""Marshmallow schemas for Irrigation Scheduling."""

from marshmallow import Schema, fields, validate

from agrimind.common.constants import (
    BUDGET_PERIODS,
    IRRIGATION_FREQUENCIES,
    IRRIGATION_METHODS,
    WATER_SOURCES,
)


class IrrigationScheduleCreateSchema(Schema):
    plot_id = fields.Int(required=True)
    schedule_code = fields.Str(load_default=None, allow_none=True, validate=validate.Length(min=3, max=50))
    title = fields.Str(required=True, validate=validate.Length(min=2, max=120))
    crop_name = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=80))
    irrigation_method = fields.Str(load_default="Drip", validate=validate.OneOf(IRRIGATION_METHODS))
    frequency = fields.Str(load_default="every_3_days", validate=validate.OneOf(IRRIGATION_FREQUENCIES))
    interval_days = fields.Int(load_default=None, allow_none=True, validate=validate.Range(min=1, max=60))
    start_date = fields.Date(required=True)
    end_date = fields.Date(load_default=None, allow_none=True)
    preferred_time = fields.Str(load_default="06:00", validate=validate.Regexp(r"^\d{2}:\d{2}$"))
    duration_minutes = fields.Int(load_default=45, validate=validate.Range(min=5, max=1440))
    planned_liters = fields.Float(required=True, validate=validate.Range(min=1.0, max=5000000.0))
    notes = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=2000))


class IrrigationScheduleUpdateSchema(Schema):
    title = fields.Str(validate=validate.Length(min=2, max=120))
    crop_name = fields.Str(allow_none=True, validate=validate.Length(max=80))
    irrigation_method = fields.Str(validate=validate.OneOf(IRRIGATION_METHODS))
    frequency = fields.Str(validate=validate.OneOf(IRRIGATION_FREQUENCIES))
    interval_days = fields.Int(validate=validate.Range(min=1, max=60))
    end_date = fields.Date(allow_none=True)
    preferred_time = fields.Str(validate=validate.Regexp(r"^\d{2}:\d{2}$"))
    duration_minutes = fields.Int(validate=validate.Range(min=5, max=1440))
    planned_liters = fields.Float(validate=validate.Range(min=1.0, max=5000000.0))
    notes = fields.Str(allow_none=True, validate=validate.Length(max=2000))


class WaterLogCreateSchema(Schema):
    plot_id = fields.Int(required=True)
    schedule_id = fields.Int(load_default=None, allow_none=True)
    irrigated_date = fields.Date(required=True)
    water_source = fields.Str(load_default="borewell", validate=validate.OneOf(WATER_SOURCES))
    irrigation_method = fields.Str(load_default="Drip", validate=validate.OneOf(IRRIGATION_METHODS))
    volume_liters = fields.Float(required=True, validate=validate.Range(min=1.0, max=10000000.0))
    duration_minutes = fields.Int(load_default=45, validate=validate.Range(min=1, max=1440))
    flow_rate_lpm = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.1, max=50000.0))
    moisture_before_pct = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.0, max=100.0))
    moisture_after_pct = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.0, max=100.0))
    pump_energy_kwh = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.0, max=5000.0))
    notes = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=2000))


class WaterBudgetCreateSchema(Schema):
    farm_id = fields.Int(required=True)
    water_source = fields.Str(load_default="borewell", validate=validate.OneOf(WATER_SOURCES))
    period_type = fields.Str(load_default="monthly", validate=validate.OneOf(BUDGET_PERIODS))
    period_start = fields.Date(required=True)
    period_end = fields.Date(required=True)
    allocated_liters = fields.Float(required=True, validate=validate.Range(min=1.0, max=100000000.0))
    alert_threshold_pct = fields.Int(load_default=80, validate=validate.Range(min=10, max=100))
    notes = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=1000))


class CropWaterRequirementSchema(Schema):
    plot_id = fields.Int(load_default=None, allow_none=True)
    crop_name = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=80))
    growth_stage = fields.Str(
        load_default="mid_season",
        validate=validate.OneOf(("initial", "development", "mid_season", "late_season")),
    )
    area_acres = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.05, max=10000.0))
    soil_type = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=60))
    irrigation_method = fields.Str(load_default=None, allow_none=True, validate=validate.OneOf(IRRIGATION_METHODS))
    temp_min_c = fields.Float(load_default=18.0, validate=validate.Range(min=-10.0, max=45.0))
    temp_max_c = fields.Float(load_default=32.0, validate=validate.Range(min=-5.0, max=55.0))
    humidity_pct = fields.Float(load_default=55.0, validate=validate.Range(min=5.0, max=100.0))
    wind_speed_kmh = fields.Float(load_default=8.0, validate=validate.Range(min=0.0, max=100.0))
    rainfall_mm_day = fields.Float(load_default=0.0, validate=validate.Range(min=0.0, max=300.0))
    soil_moisture_pct = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.0, max=100.0))
