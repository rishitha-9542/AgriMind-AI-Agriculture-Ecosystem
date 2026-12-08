"""Marshmallow validation schemas for Phase 6 Field Scouting Missions & Observations."""

from marshmallow import Schema, fields, validate

SCOUTING_FOCUSES = (
    "pest_infestation",
    "weed_pressure",
    "emergence_count",
    "irrigation_uniformity",
    "nutrient_deficiency",
    "post_storm_damage",
)
SCOUTING_PRIORITIES = ("low", "normal", "high", "urgent")
OBSERVATION_CATEGORIES = ("pest", "weed", "disease", "moisture", "crop_stand", "hardware_fault")


class ScoutingMissionCreateSchema(Schema):
    plot_id = fields.Int(required=True, validate=validate.Range(min=1))
    assigned_scout_id = fields.Int(load_default=None, allow_none=True, validate=validate.Range(min=1))
    title = fields.Str(required=True, validate=validate.Length(min=3, max=160))
    target_focus = fields.Str(load_default="pest_infestation", validate=validate.OneOf(SCOUTING_FOCUSES))
    scheduled_date = fields.Date(required=True)
    priority = fields.Str(load_default="normal", validate=validate.OneOf(SCOUTING_PRIORITIES))


class ScoutingObservationCreateSchema(Schema):
    zone_id = fields.Int(load_default=None, allow_none=True, validate=validate.Range(min=1))
    category = fields.Str(required=True, validate=validate.OneOf(OBSERVATION_CATEGORIES))
    severity_score = fields.Int(required=True, validate=validate.Range(min=1, max=5))
    affected_area_pct = fields.Float(load_default=10.0, validate=validate.Range(min=0, max=100))
    latitude = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=-90, max=90))
    longitude = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=-180, max=180))
    recommended_intervention = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=250))
    notes = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=1000))
