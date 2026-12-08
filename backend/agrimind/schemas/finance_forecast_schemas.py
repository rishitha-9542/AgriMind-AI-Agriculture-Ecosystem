"""Marshmallow validation schemas for Phase 6 Cashflow Forecasting."""

from marshmallow import Schema, fields, validate


class ForecastGenerateSchema(Schema):
    farm_id = fields.Int(required=True, validate=validate.Range(min=1))
    forecast_name = fields.Str(required=True, validate=validate.Length(min=3, max=140))
    start_month = fields.Str(load_default="2026-12", validate=validate.Regexp(r"^\d{4}-\d{2}$"))
    horizon_months = fields.Int(load_default=6, validate=validate.Range(min=3, max=12))
    opening_cash_balance = fields.Float(load_default=50000.0, validate=validate.Range(min=-10000000, max=100000000))
    include_active_loans = fields.Bool(load_default=True)
    include_rotation_plans = fields.Bool(load_default=True)
    expected_harvest_revenue = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0, max=100000000))
    monthly_operating_expense = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0, max=50000000))


class ForecastScenarioCreateSchema(Schema):
    scenario_name = fields.Str(required=True, validate=validate.Length(min=2, max=120))
    yield_shock_pct = fields.Float(load_default=0.0, validate=validate.Range(min=-70, max=100))
    price_shock_pct = fields.Float(load_default=0.0, validate=validate.Range(min=-70, max=150))
    input_cost_shock_pct = fields.Float(load_default=0.0, validate=validate.Range(min=-40, max=150))
