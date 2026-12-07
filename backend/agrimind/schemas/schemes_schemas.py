"""Marshmallow schemas for Government Schemes Catalog."""

from marshmallow import Schema, fields, validate

from agrimind.common.constants import SCHEME_APPLICATION_STATUSES, SCHEME_CATEGORIES


class GovernmentSchemeCreateSchema(Schema):
    scheme_code = fields.Str(load_default=None, allow_none=True, validate=validate.Length(min=3, max=50))
    title = fields.Str(required=True, validate=validate.Length(min=3, max=160))
    category = fields.Str(load_default="income_support", validate=validate.OneOf(SCHEME_CATEGORIES))
    ministry_or_agency = fields.Str(required=True, validate=validate.Length(min=2, max=140))
    state_scope = fields.Str(load_default="All India", validate=validate.Length(min=2, max=80))
    subsidy_pct = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.0, max=100.0))
    max_benefit_amount = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.0, max=100000000.0))
    min_land_acres = fields.Float(load_default=0.0, validate=validate.Range(min=0.0, max=10000.0))
    max_land_acres = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.1, max=10000.0))
    required_irrigation_types = fields.List(fields.Str(), load_default=list)
    target_crops = fields.List(fields.Str(), load_default=list)
    required_documents = fields.List(fields.Str(), load_default=list)
    application_deadline = fields.Date(load_default=None, allow_none=True)
    is_active = fields.Bool(load_default=True)
    description = fields.Str(required=True, validate=validate.Length(min=5, max=4000))
    benefits_summary = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=2000))


class GovernmentSchemeUpdateSchema(Schema):
    title = fields.Str(validate=validate.Length(min=3, max=160))
    category = fields.Str(validate=validate.OneOf(SCHEME_CATEGORIES))
    state_scope = fields.Str(validate=validate.Length(min=2, max=80))
    subsidy_pct = fields.Float(allow_none=True, validate=validate.Range(min=0.0, max=100.0))
    max_benefit_amount = fields.Float(allow_none=True, validate=validate.Range(min=0.0, max=100000000.0))
    min_land_acres = fields.Float(validate=validate.Range(min=0.0, max=10000.0))
    max_land_acres = fields.Float(allow_none=True, validate=validate.Range(min=0.1, max=10000.0))
    required_irrigation_types = fields.List(fields.Str())
    target_crops = fields.List(fields.Str())
    required_documents = fields.List(fields.Str())
    application_deadline = fields.Date(allow_none=True)
    is_active = fields.Bool()
    description = fields.Str(validate=validate.Length(min=5, max=4000))
    benefits_summary = fields.Str(allow_none=True, validate=validate.Length(max=2000))


class SchemeApplicationCreateSchema(Schema):
    scheme_id = fields.Int(required=True)
    farm_id = fields.Int(required=True)
    requested_benefit_amount = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.0, max=100000000.0))
    submitted_documents = fields.List(fields.Str(), load_default=list)
    notes = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=2000))


class SchemeApplicationReviewSchema(Schema):
    status = fields.Str(
        required=True,
        validate=validate.OneOf(tuple(s for s in SCHEME_APPLICATION_STATUSES if s != "submitted")),
    )
    approved_amount = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.0, max=100000000.0))
    reviewer_notes = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=2000))
