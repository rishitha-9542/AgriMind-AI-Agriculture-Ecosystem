"""Marshmallow validation schemas for Phase 6 Disease Outbreak Intelligence."""

from marshmallow import Schema, fields, validate

OUTBREAK_STATUSES = ("monitoring", "active", "contained", "resolved")
SEVERITY_TIERS = ("low", "moderate", "high", "critical")


class OutbreakAlertCreateSchema(Schema):
    farm_id = fields.Int(load_default=None, allow_none=True, validate=validate.Range(min=1))
    district = fields.Str(required=True, validate=validate.Length(min=2, max=100))
    state = fields.Str(required=True, validate=validate.Length(min=2, max=100))
    crop_name = fields.Str(required=True, validate=validate.Length(min=2, max=100))
    disease_name = fields.Str(required=True, validate=validate.Length(min=2, max=140))
    confirmed_cases_count = fields.Int(load_default=1, validate=validate.Range(min=1, max=10000))
    advisory_summary = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=2000))


class SprayProtocolGenerateSchema(Schema):
    farm_id = fields.Int(required=True, validate=validate.Range(min=1))
    plot_id = fields.Int(load_default=None, allow_none=True, validate=validate.Range(min=1))
    outbreak_alert_id = fields.Int(load_default=None, allow_none=True, validate=validate.Range(min=1))
    crop_name = fields.Str(required=True, validate=validate.Length(min=2, max=100))
    target_disease = fields.Str(required=True, validate=validate.Length(min=2, max=140))
    protocol_name = fields.Str(load_default=None, allow_none=True, validate=validate.Length(min=3, max=160))
