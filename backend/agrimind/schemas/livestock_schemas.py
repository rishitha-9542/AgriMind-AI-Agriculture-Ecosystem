"""Marshmallow validation schemas for Dairy & Livestock Management."""

from marshmallow import Schema, fields, validate


class HerdCreateSchema(Schema):
    farm_id = fields.Int(required=True)
    species = fields.Str(required=True, validate=validate.OneOf(["cattle", "buffalo", "goat", "sheep", "poultry"]))
    breed = fields.Str(required=True, validate=validate.Length(min=2, max=80))
    head_count = fields.Int(required=True, validate=validate.Range(min=1, max=50000))
    lactating_count = fields.Int(load_default=0, validate=validate.Range(min=0, max=50000))
    avg_body_weight_kg = fields.Float(load_default=420.0, validate=validate.Range(min=1, max=1500))
    housing_system = fields.Str(load_default="loose_barn", validate=validate.OneOf(["loose_barn", "tie_stall", "free_range", "deep_litter"]))


class MilkYieldCreateSchema(Schema):
    herd_id = fields.Int(required=True)
    log_date = fields.Date(required=True)
    shift = fields.Str(load_default="combined", validate=validate.OneOf(["morning", "evening", "combined"]))
    liters_produced = fields.Float(required=True, validate=validate.Range(min=0, max=100000))
    fat_pct = fields.Float(load_default=4.2, validate=validate.Range(min=1.5, max=12.0))
    snf_pct = fields.Float(load_default=8.5, validate=validate.Range(min=5.0, max=12.0))
    rate_per_liter_inr = fields.Float(load_default=None, allow_none=True, validate=validate.Range(min=5, max=250))


class VetEventCreateSchema(Schema):
    herd_id = fields.Int(required=True)
    event_type = fields.Str(required=True, validate=validate.OneOf(["vaccination", "deworming", "treatment", "inspection"]))
    protocol_name = fields.Str(required=True, validate=validate.Length(min=2, max=120))
    event_date = fields.Date(required=True)
    next_due_date = fields.Date(load_default=None, allow_none=True)
    animals_treated = fields.Int(required=True, validate=validate.Range(min=1, max=50000))
    withdrawal_days = fields.Int(load_default=0, validate=validate.Range(min=0, max=180))
    cost_inr = fields.Float(load_default=0.0, validate=validate.Range(min=0, max=1000000))
    notes = fields.Str(load_default=None, allow_none=True)


class RationComputeSchema(Schema):
    herd_id = fields.Int(required=True)
    green_fodder_kg_head = fields.Float(required=True, validate=validate.Range(min=0, max=60))
    dry_fodder_kg_head = fields.Float(required=True, validate=validate.Range(min=0, max=30))
    concentrate_kg_head = fields.Float(required=True, validate=validate.Range(min=0, max=20))
    mineral_mix_g_head = fields.Float(load_default=50.0, validate=validate.Range(min=0, max=300))
