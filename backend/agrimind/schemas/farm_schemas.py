"""Marshmallow schemas for Farm and Plot management."""

from marshmallow import Schema, ValidationError, fields, validate, validates_schema

from agrimind.common.constants import IRRIGATION_TYPES, OWNERSHIP_TYPES, PLOT_STATUSES, SOIL_TYPES


class FarmCreateSchema(Schema):
    name = fields.Str(required=True, validate=validate.Length(min=2, max=150))
    farm_code = fields.Str(load_default=None, allow_none=True, validate=validate.Length(min=2, max=40))
    description = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=2000))
    location_address = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=255))
    village_or_city = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=100))
    district = fields.Str(required=True, validate=validate.Length(min=2, max=100))
    state = fields.Str(required=True, validate=validate.Length(min=2, max=100))
    country = fields.Str(load_default="India", validate=validate.Length(min=2, max=100))
    latitude = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=-90, max=90))
    longitude = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=-180, max=180))
    total_area_acres = fields.Float(required=True, validate=validate.Range(min=0.01, max=1000000))
    primary_water_source = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=80))
    ownership_type = fields.Str(load_default="owned", validate=validate.OneOf(OWNERSHIP_TYPES))
    owner_id = fields.Int(load_default=None, allow_none=True)
    assigned_officer_id = fields.Int(load_default=None, allow_none=True)


class FarmUpdateSchema(Schema):
    name = fields.Str(validate=validate.Length(min=2, max=150))
    description = fields.Str(allow_none=True, validate=validate.Length(max=2000))
    location_address = fields.Str(allow_none=True, validate=validate.Length(max=255))
    village_or_city = fields.Str(allow_none=True, validate=validate.Length(max=100))
    district = fields.Str(validate=validate.Length(min=2, max=100))
    state = fields.Str(validate=validate.Length(min=2, max=100))
    country = fields.Str(validate=validate.Length(min=2, max=100))
    latitude = fields.Float(allow_none=True, validate=validate.Range(min=-90, max=90))
    longitude = fields.Float(allow_none=True, validate=validate.Range(min=-180, max=180))
    total_area_acres = fields.Float(validate=validate.Range(min=0.01, max=1000000))
    primary_water_source = fields.Str(allow_none=True, validate=validate.Length(max=80))
    ownership_type = fields.Str(validate=validate.OneOf(OWNERSHIP_TYPES))
    assigned_officer_id = fields.Int(allow_none=True)
    is_active = fields.Bool()


class FarmStatusSchema(Schema):
    is_active = fields.Bool(required=True)


class PlotCreateSchema(Schema):
    plot_code = fields.Str(load_default=None, allow_none=True, validate=validate.Length(min=1, max=40))
    name = fields.Str(required=True, validate=validate.Length(min=2, max=120))
    length_meters = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.1, max=100000))
    width_meters = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0.1, max=100000))
    area_acres = fields.Float(required=True, validate=validate.Range(min=0.01, max=500000))
    soil_type = fields.Str(required=True, validate=validate.OneOf(SOIL_TYPES))
    irrigation_type = fields.Str(required=True, validate=validate.OneOf(IRRIGATION_TYPES))
    current_crop = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=100))
    crop_variety = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=100))
    planting_date = fields.Date(load_default=None, allow_none=True)
    expected_harvest_date = fields.Date(load_default=None, allow_none=True)
    status = fields.Str(load_default="active", validate=validate.OneOf(PLOT_STATUSES))
    notes = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=2000))

    @validates_schema
    def check_dates(self, data, **kwargs):
        planting = data.get("planting_date")
        harvest = data.get("expected_harvest_date")
        if planting and harvest and harvest < planting:
            raise ValidationError("Expected harvest date cannot be earlier than planting date.", "expected_harvest_date")


class PlotUpdateSchema(Schema):
    name = fields.Str(validate=validate.Length(min=2, max=120))
    length_meters = fields.Float(allow_none=True, validate=validate.Range(min=0.1, max=100000))
    width_meters = fields.Float(allow_none=True, validate=validate.Range(min=0.1, max=100000))
    area_acres = fields.Float(validate=validate.Range(min=0.01, max=500000))
    soil_type = fields.Str(validate=validate.OneOf(SOIL_TYPES))
    irrigation_type = fields.Str(validate=validate.OneOf(IRRIGATION_TYPES))
    current_crop = fields.Str(allow_none=True, validate=validate.Length(max=100))
    crop_variety = fields.Str(allow_none=True, validate=validate.Length(max=100))
    planting_date = fields.Date(allow_none=True)
    expected_harvest_date = fields.Date(allow_none=True)
    status = fields.Str(validate=validate.OneOf(PLOT_STATUSES))
    notes = fields.Str(allow_none=True, validate=validate.Length(max=2000))
    change_notes = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=500))

    @validates_schema
    def check_dates(self, data, **kwargs):
        planting = data.get("planting_date")
        harvest = data.get("expected_harvest_date")
        if planting and harvest and harvest < planting:
            raise ValidationError("Expected harvest date cannot be earlier than planting date.", "expected_harvest_date")
