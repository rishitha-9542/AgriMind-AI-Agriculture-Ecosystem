"""Marshmallow validation schemas for Phase 6 IoT Field Automation."""

from marshmallow import Schema, fields, validate

from agrimind.common.constants import IOT_METRIC_KEYS, WATER_SOURCES

IOT_AUTOMATION_OPERATORS = ("lt", "lte", "gt", "gte")
IOT_AUTOMATION_ACTIONS = (
    "auto_irrigate",
    "pump_shutoff",
    "fertilizer_dosing_alert",
    "cold_storage_defrost",
)


class IotAutomationTriggerCreateSchema(Schema):
    farm_id = fields.Int(required=True, validate=validate.Range(min=1))
    plot_id = fields.Int(load_default=None, allow_none=True, validate=validate.Range(min=1))
    device_id = fields.Int(load_default=None, allow_none=True, validate=validate.Range(min=1))
    irrigation_schedule_id = fields.Int(load_default=None, allow_none=True, validate=validate.Range(min=1))
    name = fields.Str(required=True, validate=validate.Length(min=2, max=140))
    trigger_metric = fields.Str(required=True, validate=validate.OneOf(IOT_METRIC_KEYS))
    operator = fields.Str(load_default="lt", validate=validate.OneOf(IOT_AUTOMATION_OPERATORS))
    threshold_value = fields.Float(required=True)
    action_type = fields.Str(required=True, validate=validate.OneOf(IOT_AUTOMATION_ACTIONS))
    water_source = fields.Str(load_default="drip_tank", validate=validate.OneOf(WATER_SOURCES))
    action_duration_minutes = fields.Int(load_default=30, validate=validate.Range(min=1, max=720))
    action_volume_liters = fields.Float(load_default=500.0, validate=validate.Range(min=0, max=250000))
    cooldown_minutes = fields.Int(load_default=120, validate=validate.Range(min=1, max=10080))


class IotAutomationTriggerUpdateSchema(Schema):
    is_active = fields.Bool()
    threshold_value = fields.Float()
    action_duration_minutes = fields.Int(validate=validate.Range(min=1, max=720))
    action_volume_liters = fields.Float(validate=validate.Range(min=0, max=250000))
    cooldown_minutes = fields.Int(validate=validate.Range(min=1, max=10080))
