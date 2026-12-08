"""Marshmallow validation schemas for Phase 6 Crop Insurance Policies & Claims."""

from marshmallow import Schema, ValidationError, fields, validate, validates_schema

COVERAGE_TYPES = ("yield_loss", "weather_parametric", "hail_frost", "comprehensive")
LOSS_CAUSES = ("drought", "excess_rain", "hailstorm", "frost", "pest_outbreak")
CLAIM_STATUSES = ("submitted", "under_assessment", "approved", "paid", "rejected")


class InsurancePolicyCreateSchema(Schema):
    farm_id = fields.Int(required=True, validate=validate.Range(min=1))
    plot_id = fields.Int(load_default=None, allow_none=True, validate=validate.Range(min=1))
    insurer_name = fields.Str(required=True, validate=validate.Length(min=2, max=140))
    scheme_name = fields.Str(required=True, validate=validate.Length(min=2, max=140))
    crop_name = fields.Str(required=True, validate=validate.Length(min=2, max=100))
    coverage_type = fields.Str(load_default="comprehensive", validate=validate.OneOf(COVERAGE_TYPES))
    sum_insured = fields.Float(required=True, validate=validate.Range(min=1000, max=100000000))
    premium_amount = fields.Float(required=True, validate=validate.Range(min=10, max=10000000))
    farmer_premium_share = fields.Float(required=True, validate=validate.Range(min=0, max=10000000))
    threshold_rainfall_deficit_pct = fields.Float(load_default=30.0, validate=validate.Range(min=5, max=95))
    start_date = fields.Date(required=True)
    end_date = fields.Date(required=True)

    @validates_schema
    def validate_dates_and_premium(self, data, **_kwargs):
        if data["end_date"] <= data["start_date"]:
            raise ValidationError("end_date must be after start_date.", field_name="end_date")
        if data["farmer_premium_share"] > data["premium_amount"]:
            raise ValidationError(
                "farmer_premium_share cannot exceed total premium_amount.",
                field_name="farmer_premium_share",
            )


class InsuranceClaimCreateSchema(Schema):
    policy_id = fields.Int(required=True, validate=validate.Range(min=1))
    weather_advisory_id = fields.Int(load_default=None, allow_none=True, validate=validate.Range(min=1))
    loss_cause = fields.Str(required=True, validate=validate.OneOf(LOSS_CAUSES))
    incident_date = fields.Date(required=True)
    estimated_yield_loss_pct = fields.Float(required=True, validate=validate.Range(min=1, max=100))
    assessment_notes = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=2000))


class InsuranceClaimTransitionSchema(Schema):
    status = fields.Str(required=True, validate=validate.OneOf(CLAIM_STATUSES))
    approved_payout = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0, max=100000000))
    assessment_notes = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=2000))
