"""Phase 6 Multi-Season Crop Rotation Planner & Yield Intelligence ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class CropRotationPlan(TimestampMixin, db.Model):
    """Saved multi-season crop rotation plan tied to a farm plot and soil nutrients."""

    __tablename__ = "crop_rotation_plans"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="CASCADE"), nullable=False, index=True)
    soil_test_id = db.Column(BIGINT_PK, db.ForeignKey("soil_tests.id", ondelete="SET NULL"), nullable=True, index=True)
    created_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    plan_name = db.Column(db.String(140), nullable=False)
    planning_horizon_seasons = db.Column(db.Integer, nullable=False, default=3)
    baseline_nitrogen = db.Column(db.Numeric(7, 2), nullable=False)
    baseline_phosphorus = db.Column(db.Numeric(7, 2), nullable=False)
    baseline_potassium = db.Column(db.Numeric(7, 2), nullable=False)
    baseline_ph = db.Column(db.Numeric(4, 2), nullable=False, default=6.8)
    rotation_score = db.Column(db.Numeric(5, 2), nullable=False)
    nitrogen_credit_kg_ha = db.Column(db.Numeric(7, 2), nullable=False, default=0.0)
    projected_net_margin = db.Column(db.Numeric(14, 2), nullable=False, default=0.0)
    status = db.Column(db.String(20), nullable=False, default="draft", index=True)
    rationale_json = db.Column(db.JSON, nullable=True)

    farm = db.relationship("Farm")
    plot = db.relationship("FarmPlot")
    seasons = db.relationship(
        "CropRotationSeason",
        back_populates="plan",
        cascade="all, delete-orphan",
        order_by="CropRotationSeason.season_index.asc()",
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "plot_id": self.plot_id,
            "plot_name": self.plot.name if self.plot else None,
            "soil_test_id": self.soil_test_id,
            "created_by_id": self.created_by_id,
            "plan_name": self.plan_name,
            "planning_horizon_seasons": self.planning_horizon_seasons,
            "baseline_npk": {
                "nitrogen": float(self.baseline_nitrogen),
                "phosphorus": float(self.baseline_phosphorus),
                "potassium": float(self.baseline_potassium),
                "ph": float(self.baseline_ph),
            },
            "rotation_score": float(self.rotation_score),
            "nitrogen_credit_kg_ha": float(self.nitrogen_credit_kg_ha),
            "projected_net_margin": float(self.projected_net_margin),
            "status": self.status,
            "rationale": self.rationale_json or [],
            "seasons": [s.to_dict() for s in self.seasons],
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class CropRotationSeason(TimestampMixin, db.Model):
    """Single seasonal slot within a multi-season crop rotation plan."""

    __tablename__ = "crop_rotation_seasons"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    plan_id = db.Column(
        BIGINT_PK, db.ForeignKey("crop_rotation_plans.id", ondelete="CASCADE"), nullable=False, index=True
    )
    season_index = db.Column(db.Integer, nullable=False)
    season_label = db.Column(db.String(40), nullable=False)
    crop_name = db.Column(db.String(80), nullable=False)
    botanical_family = db.Column(db.String(80), nullable=False)
    expected_yield_t_ha = db.Column(db.Numeric(7, 2), nullable=False)
    estimated_revenue = db.Column(db.Numeric(14, 2), nullable=False)
    estimated_cost = db.Column(db.Numeric(14, 2), nullable=False)
    n_delta_kg_ha = db.Column(db.Numeric(7, 2), nullable=False)
    p_delta_kg_ha = db.Column(db.Numeric(7, 2), nullable=False)
    k_delta_kg_ha = db.Column(db.Numeric(7, 2), nullable=False)
    pest_break_bonus = db.Column(db.Boolean, nullable=False, default=False)
    advisory_notes = db.Column(db.String(300), nullable=True)

    plan = db.relationship("CropRotationPlan", back_populates="seasons")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "plan_id": self.plan_id,
            "season_index": self.season_index,
            "season_label": self.season_label,
            "crop_name": self.crop_name,
            "botanical_family": self.botanical_family,
            "expected_yield_t_ha": float(self.expected_yield_t_ha),
            "estimated_revenue": float(self.estimated_revenue),
            "estimated_cost": float(self.estimated_cost),
            "n_delta_kg_ha": float(self.n_delta_kg_ha),
            "p_delta_kg_ha": float(self.p_delta_kg_ha),
            "k_delta_kg_ha": float(self.k_delta_kg_ha),
            "pest_break_bonus": self.pest_break_bonus,
            "advisory_notes": self.advisory_notes,
        }
