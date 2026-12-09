"""Phase 9 Nutrient Blend Prescriptions, Pest GDD IPM Alerts & Seed Certification ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class NutrientBlendPrescription(TimestampMixin, db.Model):
    """pH-adjusted multi-nutrient fertilizer blend & 3-stage split schedule."""

    __tablename__ = "nutrient_blend_prescriptions"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    crop_name = db.Column(db.String(60), nullable=False)
    target_yield_t_ha = db.Column(db.Numeric(6, 2), nullable=False)
    area_ha = db.Column(db.Numeric(8, 3), nullable=False)
    total_product_kg = db.Column(db.Numeric(10, 2), nullable=False)
    estimated_cost_inr = db.Column(db.Numeric(12, 2), nullable=False)
    deficit_json = db.Column(db.JSON, nullable=False, default=dict)
    blend_json = db.Column(db.JSON, nullable=False, default=dict)
    status = db.Column(db.String(30), nullable=False, default="prescribed")

    plot = db.relationship("FarmPlot", foreign_keys=[plot_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "plot_id": self.plot_id,
            "plot_name": self.plot.name if self.plot else None,
            "crop_name": self.crop_name,
            "target_yield_t_ha": float(self.target_yield_t_ha),
            "area_ha": float(self.area_ha),
            "total_product_kg": float(self.total_product_kg),
            "estimated_cost_inr": float(self.estimated_cost_inr),
            "deficit": self.deficit_json or {},
            "blend": self.blend_json or {},
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class PestIpmAlert(TimestampMixin, db.Model):
    """Degree-day pest lifecycle simulation & IPM spray window record."""

    __tablename__ = "pest_ipm_alerts"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    pest_key = db.Column(db.String(60), nullable=False, index=True)
    generation_number = db.Column(db.Integer, nullable=False, default=1)
    cumulative_gdd = db.Column(db.Numeric(8, 2), nullable=False)
    current_stage = db.Column(db.String(50), nullable=False)
    action_urgency = db.Column(db.String(30), nullable=False, index=True)
    ipm_guidance = db.Column(db.Text, nullable=False)
    acknowledged = db.Column(db.Boolean, nullable=False, default=False)

    plot = db.relationship("FarmPlot", foreign_keys=[plot_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "plot_id": self.plot_id,
            "plot_name": self.plot.name if self.plot else None,
            "pest_key": self.pest_key,
            "generation_number": self.generation_number,
            "cumulative_gdd": float(self.cumulative_gdd),
            "current_stage": self.current_stage,
            "action_urgency": self.action_urgency,
            "ipm_guidance": self.ipm_guidance,
            "acknowledged": self.acknowledged,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class SeedLotCertification(TimestampMixin, db.Model):
    """Ellis-Roberts seed lot viability assay & sowing certification status."""

    __tablename__ = "seed_lot_certifications"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    certified_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    lot_code = db.Column(db.String(50), unique=True, nullable=False, index=True)
    crop = db.Column(db.String(60), nullable=False)
    initial_germination_pct = db.Column(db.Numeric(5, 2), nullable=False)
    predicted_germination_pct = db.Column(db.Numeric(5, 2), nullable=False)
    moisture_pct = db.Column(db.Numeric(4, 2), nullable=False)
    storage_temp_c = db.Column(db.Numeric(5, 2), nullable=False)
    storage_days = db.Column(db.Integer, nullable=False)
    remaining_certified_days = db.Column(db.Integer, nullable=False)
    certified_viable = db.Column(db.Boolean, nullable=False, default=True)
    recommended_action = db.Column(db.String(40), nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "lot_code": self.lot_code,
            "crop": self.crop,
            "initial_germination_pct": float(self.initial_germination_pct),
            "predicted_germination_pct": float(self.predicted_germination_pct),
            "moisture_pct": float(self.moisture_pct),
            "storage_temp_c": float(self.storage_temp_c),
            "storage_days": self.storage_days,
            "remaining_certified_days": self.remaining_certified_days,
            "certified_viable": self.certified_viable,
            "recommended_action": self.recommended_action,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
