"""Marshmallow validation schemas for Phase 6 Weather Observations & Advisories."""

from marshmallow import Schema, ValidationError, fields, validate, validates_schema

from agrimind.common.constants import IOT_SEVERITIES, WEATHER_ADVISORY_TYPES, WEATHER_RECORD_KINDS

WEATHER_SOURCES = ("farm_station", "imd_feed", "iot_node", "manual")


class WeatherObservationCreateSchema(Schema):
    farm_id = fields.Int(required=True, validate=validate.Range(min=1))
    observed_date = fields.Date(required=True)
    record_kind = fields.Str(load_default="observed", validate=validate.OneOf(WEATHER_RECORD_KINDS))
    source = fields.Str(load_default="farm_station", validate=validate.OneOf(WEATHER_SOURCES))
    temp_min_c = fields.Float(required=True, validate=validate.Range(min=-40, max=60))
    temp_max_c = fields.Float(required=True, validate=validate.Range(min=-40, max=65))
    humidity_pct = fields.Float(required=True, validate=validate.Range(min=0, max=100))
    rainfall_mm = fields.Float(load_default=0.0, validate=validate.Range(min=0, max=1000))
    wind_speed_kmh = fields.Float(load_default=6.0, validate=validate.Range(min=0, max=250))
    solar_radiation_mj_m2 = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0, max=50))
    notes = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=300))

    @validates_schema
    def validate_temp_order(self, data, **_kwargs):
        if data["temp_min_c"] > data["temp_max_c"]:
            raise ValidationError("temp_min_c cannot exceed temp_max_c.", field_name="temp_min_c")


class WeatherAdvisoryCreateSchema(Schema):
    farm_id = fields.Int(required=True, validate=validate.Range(min=1))
    plot_id = fields.Int(load_default=None, allow_none=True, validate=validate.Range(min=1))
    advisory_type = fields.Str(required=True, validate=validate.OneOf(WEATHER_ADVISORY_TYPES))
    severity = fields.Str(load_default="warning", validate=validate.OneOf(IOT_SEVERITIES))
    valid_from = fields.Date(required=True)
    valid_until = fields.Date(required=True)
    headline = fields.Str(required=True, validate=validate.Length(min=4, max=180))
    recommended_action = fields.Str(required=True, validate=validate.Length(min=5, max=2000))

    @validates_schema
    def validate_dates(self, data, **_kwargs):
        if data["valid_until"] < data["valid_from"]:
            raise ValidationError("valid_until must be on or after valid_from.", field_name="valid_until")
