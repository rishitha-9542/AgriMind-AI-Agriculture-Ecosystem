"""Marshmallow validation schemas for Phase 6 Precision Ag GeoZones & Variable-Rate Prescriptions."""

from marshmallow import Schema, ValidationError, fields, validate, validates_schema

from agrimind.common.constants import PRECISION_VRA_INPUTS, PRECISION_ZONE_CLASSES


class GeoZoneCreateSchema(Schema):
    plot_id = fields.Int(required=True, validate=validate.Range(min=1))
    zone_code = fields.Str(required=True, validate=validate.Length(min=2, max=40))
    zone_name = fields.Str(required=True, validate=validate.Length(min=2, max=120))
    zone_class = fields.Str(load_default=None, allow_none=True, validate=validate.OneOf(PRECISION_ZONE_CLASSES))
    area_acres = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.05, max=2000))
    geojson_polygon = fields.Dict(required=True)
    ndvi_score = fields.Float(load_default=0.55, validate=validate.Range(min=-1.0, max=1.0))
    ndwi_score = fields.Float(load_default=0.15, validate=validate.Range(min=-1.0, max=1.0))
    moisture_index = fields.Float(load_default=45.0, validate=validate.Range(min=0.0, max=100.0))
    slope_pct = fields.Float(load_default=1.5, validate=validate.Range(min=0.0, max=60.0))
    notes = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=300))

    @validates_schema
    def validate_geojson(self, data, **_kwargs):
        poly = data.get("geojson_polygon") or {}
        if poly.get("type") != "Polygon" or not isinstance(poly.get("coordinates"), list) or not poly["coordinates"]:
            raise ValidationError("geojson_polygon must be a valid GeoJSON Polygon with coordinates.", field_name="geojson_polygon")
        ring = poly["coordinates"][0]
        if not isinstance(ring, list) or len(ring) < 3:
            raise ValidationError("Polygon outer ring requires at least 3 coordinate points.", field_name="geojson_polygon")


class VariableRatePrescriptionCreateSchema(Schema):
    zone_id = fields.Int(required=True, validate=validate.Range(min=1))
    input_category = fields.Str(required=True, validate=validate.OneOf(PRECISION_VRA_INPUTS))
    target_rate_per_acre = fields.Float(required=True, validate=validate.Range(min=0.1, max=5000))
    unit = fields.Str(load_default="kg", validate=validate.Length(min=1, max=20))
    estimated_cost = fields.Float(load_default=0.0, validate=validate.Range(min=0, max=10000000))
    rationale = fields.Str(required=True, validate=validate.Length(min=3, max=300))
