"""Marshmallow validation schemas for Phase 6 Climate Resilience & Contingency Plans."""

from marshmallow import Schema, fields, validate

CLIMATE_SEASONS = ("kharif", "rabi", "zaid", "perennial")
HAZARD_TYPES = ("drought", "flood", "heatwave", "hailstorm", "frost", "cyclone")
MITIGATION_STATUSES = ("planned", "ready", "activated", "completed")


class ClimateAssessmentCreateSchema(Schema):
    farm_id = fields.Int(required=True, validate=validate.Range(min=1))
    season = fields.Str(required=True, validate=validate.OneOf(CLIMATE_SEASONS))
    assessment_year = fields.Int(load_default=2026, validate=validate.Range(min=2020, max=2050))
    drainage_readiness_score = fields.Int(load_default=65, validate=validate.Range(min=0, max=100))
    notes = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=1000))


class ContingencyPlanCreateSchema(Schema):
    assessment_id = fields.Int(load_default=None, allow_none=True, validate=validate.Range(min=1))
    farm_id = fields.Int(required=True, validate=validate.Range(min=1))
    hazard_type = fields.Str(required=True, validate=validate.OneOf(HAZARD_TYPES))
    title = fields.Str(required=True, validate=validate.Length(min=3, max=160))
    trigger_condition = fields.Str(required=True, validate=validate.Length(min=3, max=220))
    action_checklist = fields.List(fields.Str(validate=validate.Length(min=2, max=200)), required=True, validate=validate.Length(min=1, max=12))
    estimated_cost = fields.Float(load_default=0.0, validate=validate.Range(min=0, max=10000000))


class ContingencyTransitionSchema(Schema):
    status = fields.Str(required=True, validate=validate.OneOf(MITIGATION_STATUSES))
    outcome_notes = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=1000))
