"""Marshmallow validation schemas for Soil Testing records."""

from marshmallow import Schema, fields, validate

from agrimind.common.constants import SOIL_TESTING_METHODS, SOIL_TYPES


class SoilTestCreateSchema(Schema):
    plot_id = fields.Int(required=True)
    sample_code = fields.Str(load_default=None, allow_none=True, validate=validate.Length(min=3, max=50))
    sample_date = fields.Date(required=True)
    sample_depth_cm = fields.Float(load_default=15.0, validate=validate.Range(min=1.0, max=300.0))
    testing_method = fields.Str(load_default="lab", validate=validate.OneOf(SOIL_TESTING_METHODS))
    nitrogen_kg_ha = fields.Float(required=True, validate=validate.Range(min=0.0, max=1000.0))
    phosphorus_kg_ha = fields.Float(required=True, validate=validate.Range(min=0.0, max=1000.0))
    potassium_kg_ha = fields.Float(required=True, validate=validate.Range(min=0.0, max=1500.0))
    ph = fields.Float(required=True, validate=validate.Range(min=0.0, max=14.0))
    ec_ds_m = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.0, max=30.0))
    organic_carbon_pct = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.0, max=100.0))
    moisture_pct = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.0, max=100.0))
    calcium_ppm = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.0, max=50000.0))
    magnesium_ppm = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.0, max=50000.0))
    sulfur_ppm = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.0, max=10000.0))
    zinc_ppm = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.0, max=5000.0))
    iron_ppm = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.0, max=5000.0))
    boron_ppm = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.0, max=1000.0))
    soil_texture = fields.Str(load_default=None, allow_none=True, validate=validate.OneOf(SOIL_TYPES))
    notes = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=2000))


class SoilTestUpdateSchema(Schema):
    sample_date = fields.Date()
    sample_depth_cm = fields.Float(validate=validate.Range(min=1.0, max=300.0))
    testing_method = fields.Str(validate=validate.OneOf(SOIL_TESTING_METHODS))
    nitrogen_kg_ha = fields.Float(validate=validate.Range(min=0.0, max=1000.0))
    phosphorus_kg_ha = fields.Float(validate=validate.Range(min=0.0, max=1000.0))
    potassium_kg_ha = fields.Float(validate=validate.Range(min=0.0, max=1500.0))
    ph = fields.Float(validate=validate.Range(min=0.0, max=14.0))
    ec_ds_m = fields.Float(allow_none=True, validate=validate.Range(min=0.0, max=30.0))
    organic_carbon_pct = fields.Float(allow_none=True, validate=validate.Range(min=0.0, max=100.0))
    moisture_pct = fields.Float(allow_none=True, validate=validate.Range(min=0.0, max=100.0))
    calcium_ppm = fields.Float(allow_none=True, validate=validate.Range(min=0.0, max=50000.0))
    magnesium_ppm = fields.Float(allow_none=True, validate=validate.Range(min=0.0, max=50000.0))
    sulfur_ppm = fields.Float(allow_none=True, validate=validate.Range(min=0.0, max=10000.0))
    zinc_ppm = fields.Float(allow_none=True, validate=validate.Range(min=0.0, max=5000.0))
    iron_ppm = fields.Float(allow_none=True, validate=validate.Range(min=0.0, max=5000.0))
    boron_ppm = fields.Float(allow_none=True, validate=validate.Range(min=0.0, max=1000.0))
    soil_texture = fields.Str(allow_none=True, validate=validate.OneOf(SOIL_TYPES))
    notes = fields.Str(allow_none=True, validate=validate.Length(max=2000))


class LabReportCreateSchema(Schema):
    plot_id = fields.Int(required=True)
    soil_test_id = fields.Int(load_default=None, allow_none=True)
    report_code = fields.Str(load_default=None, allow_none=True, validate=validate.Length(min=3, max=50))
    lab_name = fields.Str(required=True, validate=validate.Length(min=2, max=150))
    lab_accreditation_no = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=80))
    technician_name = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=120))
    received_date = fields.Date(load_default=None, allow_none=True)
    report_date = fields.Date(required=True)
    summary_findings = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=4000))


class LabReportVerifySchema(Schema):
    status = fields.Str(required=True, validate=validate.OneOf(("verified", "rejected")))
    verification_notes = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=2000))
