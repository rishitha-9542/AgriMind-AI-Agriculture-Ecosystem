"""Marshmallow validation schemas for AI Crop Recommendation and Disease Detection."""

from marshmallow import Schema, fields, validate


class CropRecommendSchema(Schema):
    nitrogen = fields.Float(required=True, validate=validate.Range(min=0, max=500))
    phosphorus = fields.Float(required=True, validate=validate.Range(min=0, max=500))
    potassium = fields.Float(required=True, validate=validate.Range(min=0, max=500))
    ph = fields.Float(required=True, validate=validate.Range(min=0, max=14))
    temperature_c = fields.Float(required=True, validate=validate.Range(min=-20, max=65))
    humidity_pct = fields.Float(required=True, validate=validate.Range(min=0, max=100))
    rainfall_mm = fields.Float(required=True, validate=validate.Range(min=0, max=5000))
    farm_id = fields.Int(load_default=None, allow_none=True)
    plot_id = fields.Int(load_default=None, allow_none=True)
