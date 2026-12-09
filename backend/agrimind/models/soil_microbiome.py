"""Phase 10 Soil Microbiome, Biofertilizer Inoculation & Compost Curing ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class SoilMicrobiomeAssay(TimestampMixin, db.Model):
    """Biological soil health assay measuring microbial biomass, respiration & fungal:bacterial ratio."""

    __tablename__ = "soil_microbiome_assays"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="CASCADE"), nullable=False, index=True)
    recorded_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    assay_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    sample_date = db.Column(db.Date, nullable=False, index=True)
    microbial_biomass_c_mg_kg = db.Column(db.Numeric(8, 2), nullable=False)
    soil_respiration_co2_ppm = db.Column(db.Numeric(8, 2), nullable=False)
    fungal_bacterial_ratio = db.Column(db.Numeric(5, 3), nullable=False)
    rhizobia_cfu_log10 = db.Column(db.Numeric(5, 2), nullable=False, default=6.2)
    mycorrhiza_colonization_pct = db.Column(db.Numeric(5, 2), nullable=False, default=35.0)
    biological_health_score = db.Column(db.Numeric(5, 2), nullable=False)
    health_tier = db.Column(db.String(30), nullable=False, index=True)

    plot = db.relationship("FarmPlot", foreign_keys=[plot_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "plot_id": self.plot_id,
            "plot_name": self.plot.name if self.plot else None,
            "assay_code": self.assay_code,
            "sample_date": self.sample_date.isoformat() if self.sample_date else None,
            "microbial_biomass_c_mg_kg": float(self.microbial_biomass_c_mg_kg),
            "soil_respiration_co2_ppm": float(self.soil_respiration_co2_ppm),
            "fungal_bacterial_ratio": float(self.fungal_bacterial_ratio),
            "rhizobia_cfu_log10": float(self.rhizobia_cfu_log10),
            "mycorrhiza_colonization_pct": float(self.mycorrhiza_colonization_pct),
            "biological_health_score": float(self.biological_health_score),
            "health_tier": self.health_tier,
        }


class BiofertilizerInoculationLog(TimestampMixin, db.Model):
    """Consortium biofertilizer (Rhizobium, Azospirillum, PSB, VAM) seed/soil application log."""

    __tablename__ = "biofertilizer_inoculation_logs"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="CASCADE"), nullable=False, index=True)
    applied_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    inoculant_strain = db.Column(db.String(80), nullable=False)
    carrier_medium = db.Column(db.String(40), nullable=False, default="liquid_consortium")
    application_method = db.Column(db.String(40), nullable=False, default="seed_treatment")
    dosage_ml_or_g_per_acre = db.Column(db.Numeric(8, 2), nullable=False)
    viable_cfu_per_ml = db.Column(db.String(30), nullable=False, default="1e9")
    estimated_n_fixation_kg_ha = db.Column(db.Numeric(7, 2), nullable=False, default=25.0)
    applied_date = db.Column(db.Date, nullable=False, index=True)

    plot = db.relationship("FarmPlot", foreign_keys=[plot_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "plot_id": self.plot_id,
            "plot_name": self.plot.name if self.plot else None,
            "inoculant_strain": self.inoculant_strain,
            "carrier_medium": self.carrier_medium,
            "application_method": self.application_method,
            "dosage_ml_or_g_per_acre": float(self.dosage_ml_or_g_per_acre),
            "viable_cfu_per_ml": self.viable_cfu_per_ml,
            "estimated_n_fixation_kg_ha": float(self.estimated_n_fixation_kg_ha),
            "applied_date": self.applied_date.isoformat() if self.applied_date else None,
        }


class CompostBatchCuring(TimestampMixin, db.Model):
    """Thermophilic vermicompost & enriched FYM curing batch with C:N ratio & pathogen kill checks."""

    __tablename__ = "compost_batch_curings"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    managed_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    batch_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    feedstock_blend = db.Column(db.String(140), nullable=False)
    tonnes_input = db.Column(db.Numeric(9, 2), nullable=False)
    initial_cn_ratio = db.Column(db.Numeric(5, 2), nullable=False, default=32.0)
    current_cn_ratio = db.Column(db.Numeric(5, 2), nullable=False, default=28.0)
    peak_core_temp_c = db.Column(db.Numeric(5, 2), nullable=False, default=58.0)
    thermophilic_days = db.Column(db.Integer, nullable=False, default=4)
    moisture_pct = db.Column(db.Numeric(5, 2), nullable=False, default=45.0)
    maturity_status = db.Column(db.String(30), nullable=False, default="curing", index=True)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "batch_code": self.batch_code,
            "feedstock_blend": self.feedstock_blend,
            "tonnes_input": float(self.tonnes_input),
            "initial_cn_ratio": float(self.initial_cn_ratio),
            "current_cn_ratio": float(self.current_cn_ratio),
            "peak_core_temp_c": float(self.peak_core_temp_c),
            "thermophilic_days": self.thermophilic_days,
            "moisture_pct": float(self.moisture_pct),
            "maturity_status": self.maturity_status,
        }
