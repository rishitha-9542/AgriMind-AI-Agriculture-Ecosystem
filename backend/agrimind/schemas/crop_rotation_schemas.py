"""Marshmallow validation schemas for Phase 6 Crop Rotation & Yield Sensitivity."""

from marshmallow import Schema, fields, validate


class RotationPlanCreateSchema(Schema):
    plot_id = fields.Int(required=True, validate=validate.Range(min=1))
    plan_name = fields.Str(required=True, validate=validate.Length(min=3, max=140))
    crops = fields.List(fields.Str(validate=validate.Length(min=2, max=80)), required=True, validate=validate.Length(min=2, max=6))
    season_labels = fields.List(fields.Str(validate=validate.Length(min=2, max=40)), load_default=None, allow_none=True)
    baseline_nitrogen = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0, max=400))
    baseline_phosphorus = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0, max=400))
    baseline_potassium = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0, max=400))
    baseline_ph = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=3.0, max=10.5))


class YieldSimulationSchema(Schema):
    crop_name = fields.Str(required=True, validate=validate.Length(min=2, max=80))
    area_acres = fields.Float(load_default=2.5, validate=validate.Range(min=0.1, max=5000))
    rainfall_deviation_pct = fields.Float(load_default=0.0, validate=validate.Range(min=-70, max=100))
    input_cost_inflation_pct = fields.Float(load_default=0.0, validate=validate.Range(min=-50, max=150))
    market_price_shift_pct = fields.Float(load_default=0.0, validate=validate.Range(min=-60, max=150))
