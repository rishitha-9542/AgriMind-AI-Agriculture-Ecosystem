"""Phase 6 Seasonal Climate Risk Assessment & Contingency Planning ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class ClimateRiskAssessment(TimestampMixin, db.Model):
    """Multi-hazard seasonal climate vulnerability assessment for a farm."""

    __tablename__ = "climate_risk_assessments"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    assessed_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    season = db.Column(db.String(30), nullable=False, index=True)
    assessment_year = db.Column(db.Integer, nullable=False, index=True)
    drought_risk_score = db.Column(db.Numeric(5, 2), nullable=False)
    flood_risk_score = db.Column(db.Numeric(5, 2), nullable=False)
    heatwave_risk_score = db.Column(db.Numeric(5, 2), nullable=False)
    frost_risk_score = db.Column(db.Numeric(5, 2), nullable=False)
    resilience_score = db.Column(db.Numeric(5, 2), nullable=False)
    risk_tier = db.Column(db.String(20), nullable=False, index=True)
    water_buffer_days = db.Column(db.Numeric(6, 1), nullable=False, default=0.0)
    recommendations_json = db.Column(db.JSON, nullable=True)
    notes = db.Column(db.Text, nullable=True)

    farm = db.relationship("Farm")
    assessed_by = db.relationship("User", foreign_keys=[assessed_by_id])
    plans = db.relationship(
        "ClimateContingencyPlan",
        back_populates="assessment",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "assessed_by_id": self.assessed_by_id,
            "season": self.season,
            "assessment_year": self.assessment_year,
            "drought_risk_score": float(self.drought_risk_score),
            "flood_risk_score": float(self.flood_risk_score),
            "heatwave_risk_score": float(self.heatwave_risk_score),
            "frost_risk_score": float(self.frost_risk_score),
            "resilience_score": float(self.resilience_score),
            "risk_tier": self.risk_tier,
            "water_buffer_days": float(self.water_buffer_days),
            "recommendations": self.recommendations_json or [],
            "notes": self.notes,
            "plans_count": self.plans.count(),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class ClimateContingencyPlan(TimestampMixin, db.Model):
    """Actionable hazard response playbook linked to a climate risk assessment."""

    __tablename__ = "climate_contingency_plans"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    assessment_id = db.Column(
        BIGINT_PK, db.ForeignKey("climate_risk_assessments.id", ondelete="SET NULL"), nullable=True, index=True
    )
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    hazard_type = db.Column(db.String(40), nullable=False, index=True)
    title = db.Column(db.String(160), nullable=False)
    trigger_condition = db.Column(db.String(220), nullable=False)
    action_checklist_json = db.Column(db.JSON, nullable=False)
    estimated_cost = db.Column(db.Numeric(12, 2), nullable=False, default=0.0)
    mitigation_status = db.Column(db.String(20), nullable=False, default="planned", index=True)
    activated_at = db.Column(db.DateTime, nullable=True)
    completed_at = db.Column(db.DateTime, nullable=True)
    outcome_notes = db.Column(db.Text, nullable=True)

    assessment = db.relationship("ClimateRiskAssessment", back_populates="plans")
    farm = db.relationship("Farm")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "assessment_id": self.assessment_id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "created_by_id": self.created_by_id,
            "hazard_type": self.hazard_type,
            "title": self.title,
            "trigger_condition": self.trigger_condition,
            "action_checklist": self.action_checklist_json or [],
            "estimated_cost": float(self.estimated_cost),
            "mitigation_status": self.mitigation_status,
            "activated_at": self.activated_at.isoformat() if self.activated_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "outcome_notes": self.outcome_notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
