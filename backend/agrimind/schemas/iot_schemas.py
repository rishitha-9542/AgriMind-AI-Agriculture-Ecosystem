"""Marshmallow validation schemas for Phase 6 IoT Device Registry & Telemetry."""

from marshmallow import Schema, ValidationError, fields, validate, validates_schema

from agrimind.common.constants import (
    IOT_DEVICE_STATUSES,
    IOT_DEVICE_TYPES,
    IOT_METRIC_KEYS,
    IOT_RULE_OPERATORS,
    IOT_SEVERITIES,
)


class IotDeviceCreateSchema(Schema):
    farm_id = fields.Int(required=True, validate=validate.Range(min=1))
    plot_id = fields.Int(load_default=None, allow_none=True, validate=validate.Range(min=1))
    device_uid = fields.Str(required=True, validate=validate.Length(min=3, max=64))
    name = fields.Str(required=True, validate=validate.Length(min=2, max=140))
    device_type = fields.Str(required=True, validate=validate.OneOf(IOT_DEVICE_TYPES))
    manufacturer = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=100))
    firmware_version = fields.Str(load_default="1.0.0", validate=validate.Length(min=1, max=40))
    sampling_interval_sec = fields.Int(load_default=900, validate=validate.Range(min=10, max=86400))
    calibration_offset = fields.Float(load_default=0.0, validate=validate.Range(min=-100.0, max=100.0))
    notes = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=1000))


class IotDeviceUpdateSchema(Schema):
    plot_id = fields.Int(allow_none=True, validate=validate.Range(min=1))
    name = fields.Str(validate=validate.Length(min=2, max=140))
    firmware_version = fields.Str(validate=validate.Length(min=1, max=40))
    sampling_interval_sec = fields.Int(validate=validate.Range(min=10, max=86400))
    calibration_offset = fields.Float(validate=validate.Range(min=-100.0, max=100.0))
    status = fields.Str(validate=validate.OneOf(IOT_DEVICE_STATUSES))
    notes = fields.Str(allow_none=True, validate=validate.Length(max=1000))


class IotTelemetryIngestSchema(Schema):
    device_id = fields.Int(load_default=None, allow_none=True, validate=validate.Range(min=1))
    device_uid = fields.Str(load_default=None, allow_none=True, validate=validate.Length(min=3, max=64))
    recorded_at = fields.DateTime(load_default=None, allow_none=True)
    soil_moisture_pct = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=-10, max=120))
    soil_temp_c = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=-40, max=85))
    soil_ec_ds_m = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=-1, max=30))
    soil_ph = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0, max=14))
    air_temp_c = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=-50, max=75))
    humidity_pct = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=-5, max=105))
    rainfall_mm = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0, max=1000))
    water_flow_lpm = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0, max=50000))
    battery_pct = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0, max=100))
    rssi_dbm = fields.Int(load_default=None, allow_none=True, validate=validate.Range(min=-140, max=0))

    @validates_schema
    def validate_at_least_one_metric(self, data, **_kwargs):
        metric_fields = (
            "soil_moisture_pct",
            "soil_temp_c",
            "soil_ec_ds_m",
            "soil_ph",
            "air_temp_c",
            "humidity_pct",
            "rainfall_mm",
            "water_flow_lpm",
        )
        if not any(data.get(key) is not None for key in metric_fields):
            raise ValidationError("At least one sensor metric value must be provided.", field_name="_schema")


class IotAlertRuleCreateSchema(Schema):
    farm_id = fields.Int(required=True, validate=validate.Range(min=1))
    plot_id = fields.Int(load_default=None, allow_none=True, validate=validate.Range(min=1))
    device_id = fields.Int(load_default=None, allow_none=True, validate=validate.Range(min=1))
    name = fields.Str(required=True, validate=validate.Length(min=2, max=140))
    metric_key = fields.Str(required=True, validate=validate.OneOf(IOT_METRIC_KEYS))
    operator = fields.Str(required=True, validate=validate.OneOf(IOT_RULE_OPERATORS))
    threshold_min = fields.Float(load_default=None, allow_none=True)
    threshold_max = fields.Float(load_default=None, allow_none=True)
    severity = fields.Str(load_default="warning", validate=validate.OneOf(IOT_SEVERITIES))
    cooldown_minutes = fields.Int(load_default=60, validate=validate.Range(min=1, max=10080))

    @validates_schema
    def validate_thresholds(self, data, **_kwargs):
        op = data.get("operator")
        tmin = data.get("threshold_min")
        tmax = data.get("threshold_max")
        if op in {"gt", "gte"} and tmax is None:
            raise ValidationError("threshold_max is required for gt/gte operators.", field_name="threshold_max")
        if op in {"lt", "lte"} and tmin is None:
            raise ValidationError("threshold_min is required for lt/lte operators.", field_name="threshold_min")
        if op == "outside_range":
            if tmin is None or tmax is None or tmin >= tmax:
                raise ValidationError(
                    "Both threshold_min and threshold_max with min < max are required for outside_range.",
                    field_name="threshold_min",
                )
