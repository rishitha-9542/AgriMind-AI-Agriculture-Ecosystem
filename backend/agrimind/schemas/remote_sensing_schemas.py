"""Marshmallow validation schemas for Remote Sensing & Drone Flight Plans."""

from marshmallow import Schema, fields, validate


class SatellitePassCreateSchema(Schema):
    farm_id = fields.Int(required=True)
    provider = fields.Str(load_default="Sentinel-2-L2A", validate=validate.Length(min=2, max=50))
    tile_id = fields.Str(required=True, validate=validate.Length(min=2, max=60))
    captured_at = fields.DateTime(load_default=None)
    cloud_cover_pct = fields.Float(load_default=5.0, validate=validate.Range(min=0, max=100))
    sun_elevation_deg = fields.Float(load_default=52.0, validate=validate.Range(min=5, max=90))
    spatial_resolution_m = fields.Float(load_default=10.0, validate=validate.Range(min=0.05, max=250))
    bands_meta = fields.Dict(load_default=dict)


class SpectralPixelSchema(Schema):
    cell_id = fields.Str(load_default="cell")
    red = fields.Float(required=True, validate=validate.Range(min=0, max=1))
    green = fields.Float(required=True, validate=validate.Range(min=0, max=1))
    blue = fields.Float(load_default=0.05, validate=validate.Range(min=0, max=1))
    nir = fields.Float(required=True, validate=validate.Range(min=0, max=1))
    red_edge = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0, max=1))
    swir = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=0, max=1))
    cloud_mask = fields.Bool(load_default=False)


class PlotSpectralIngestSchema(Schema):
    plot_id = fields.Int(required=True)
    pass_id = fields.Int(load_default=None, allow_none=True)
    days_after_sowing = fields.Int(load_default=30, validate=validate.Range(min=0, max=365))
    pixels = fields.List(fields.Nested(SpectralPixelSchema), required=True, validate=validate.Length(min=1, max=500))


class DroneFlightCreateSchema(Schema):
    plot_id = fields.Int(required=True)
    mission_type = fields.Str(
        load_default="multispectral_survey",
        validate=validate.OneOf(["multispectral_survey", "rgb_orthomosaic", "thermal_stress", "spot_spray"]),
    )
    altitude_m = fields.Float(load_default=45.0, validate=validate.Range(min=10, max=120))
    swath_width_m = fields.Float(load_default=18.0, validate=validate.Range(min=3, max=60))
    overlap_pct = fields.Float(load_default=75.0, validate=validate.Range(min=20, max=90))
    cruise_speed_ms = fields.Float(load_default=6.5, validate=validate.Range(min=2, max=18))
    scheduled_date = fields.Date(required=True)
