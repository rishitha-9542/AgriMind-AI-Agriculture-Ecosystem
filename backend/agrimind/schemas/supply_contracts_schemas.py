"""Marshmallow validation schemas for Phase 6 Forward Contracts, FPO Pools & Mandi Benchmarks."""

from marshmallow import Schema, ValidationError, fields, validate, validates_schema


class ForwardContractCreateSchema(Schema):
    crop_name = fields.Str(required=True, validate=validate.Length(min=2, max=100))
    quality_grade = fields.Str(load_default="Grade A", validate=validate.Length(min=2, max=40))
    contracted_quantity_kg = fields.Float(required=True, validate=validate.Range(min=10, max=10000000))
    guaranteed_price_per_kg = fields.Float(required=True, validate=validate.Range(min=1, max=100000))
    advance_deposit_amount = fields.Float(load_default=0.0, validate=validate.Range(min=0, max=50000000))
    delivery_window_start = fields.Date(required=True)
    delivery_window_end = fields.Date(required=True)
    delivery_district = fields.Str(required=True, validate=validate.Length(min=2, max=100))
    terms_notes = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=2000))

    @validates_schema
    def validate_window(self, data, **_kwargs):
        if data["delivery_window_end"] < data["delivery_window_start"]:
            raise ValidationError("delivery_window_end must be on or after start.", field_name="delivery_window_end")


class CooperativePoolCreateSchema(Schema):
    title = fields.Str(required=True, validate=validate.Length(min=3, max=160))
    crop_name = fields.Str(required=True, validate=validate.Length(min=2, max=100))
    district = fields.Str(required=True, validate=validate.Length(min=2, max=100))
    target_quantity_kg = fields.Float(required=True, validate=validate.Range(min=100, max=50000000))
    floor_price_per_kg = fields.Float(required=True, validate=validate.Range(min=1, max=100000))
    closing_date = fields.Date(required=True)


class MandiBenchmarkCreateSchema(Schema):
    market_name = fields.Str(required=True, validate=validate.Length(min=2, max=140))
    district = fields.Str(required=True, validate=validate.Length(min=2, max=100))
    state = fields.Str(required=True, validate=validate.Length(min=2, max=100))
    crop_name = fields.Str(required=True, validate=validate.Length(min=2, max=100))
    variety = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=100))
    price_date = fields.Date(required=True)
    min_price_quintal = fields.Float(required=True, validate=validate.Range(min=100, max=200000))
    modal_price_quintal = fields.Float(required=True, validate=validate.Range(min=100, max=200000))
    max_price_quintal = fields.Float(required=True, validate=validate.Range(min=100, max=200000))
    arrival_tonnes = fields.Float(load_default=15.0, validate=validate.Range(min=0, max=50000))
