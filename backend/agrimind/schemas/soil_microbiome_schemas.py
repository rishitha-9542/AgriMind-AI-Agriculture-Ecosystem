"""Marshmallow validation schemas for Soil Microbiome, Biofertilizers & Compost Curing."""

from marshmallow import Schema, fields, validate


class MicrobiomeAssayCreateSchema(Schema):
    plot_id = fields.Int(required=True)
    sample_date = fields.Date(load_default=None)
    microbial_biomass_c_mg_kg = fields.Float(required=True, validate=validate.Range(min=10, max=5000))
    soil_respiration_co2_ppm = fields.Float(required=True, validate=validate.Range(min=5, max=2500))
    fungal_bacterial_ratio = fields.Float(required=True, validate=validate.Range(min=0.05, max=8.0))
    rhizobia_cfu_log10 = fields.Float(load_default=6.2, validate=validate.Range(min=1.0, max=12.0))
    mycorrhiza_colonization_pct = fields.Float(load_default=35.0, validate=validate.Range(min=0, max=100))


class BiofertilizerLogCreateSchema(Schema):
    plot_id = fields.Int(required=True)
    inoculant_strain = fields.Str(required=True, validate=validate.Length(min=2, max=80))
    carrier_medium = fields.Str(load_default="liquid_consortium", validate=validate.OneOf(["liquid_consortium", "lignite_carrier", "granular_encapsulated"]))
    application_method = fields.Str(load_default="seed_treatment", validate=validate.OneOf(["seed_treatment", "drip_fertigation", "soil_drench", "root_dip"]))
    dosage_ml_or_g_per_acre = fields.Float(required=True, validate=validate.Range(min=10, max=50000))
    applied_date = fields.Date(load_default=None)


class CompostBatchCreateSchema(Schema):
    farm_id = fields.Int(required=True)
    feedstock_blend = fields.Str(required=True, validate=validate.Length(min=3, max=140))
    tonnes_input = fields.Float(required=True, validate=validate.Range(min=0.1, max=2000))
    initial_cn_ratio = fields.Float(load_default=32.0, validate=validate.Range(min=10, max=80))
    current_cn_ratio = fields.Float(load_default=16.0, validate=validate.Range(min=8, max=70))
    peak_core_temp_c = fields.Float(load_default=58.0, validate=validate.Range(min=20, max=85))
    thermophilic_days = fields.Int(load_default=5, validate=validate.Range(min=0, max=90))
    moisture_pct = fields.Float(load_default=45.0, validate=validate.Range(min=10, max=85))
