"""Phase 6 Crop Insurance Policy Ledger & Parametric Weather/Yield Claim ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class CropInsurancePolicy(TimestampMixin, db.Model):
    """Underwritten seasonal crop or parametric weather insurance policy."""

    __tablename__ = "crop_insurance_policies"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="SET NULL"), nullable=True, index=True)
    created_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    policy_number = db.Column(db.String(40), unique=True, nullable=False, index=True)
    insurer_name = db.Column(db.String(140), nullable=False)
    scheme_name = db.Column(db.String(140), nullable=False)
    crop_name = db.Column(db.String(100), nullable=False)
    coverage_type = db.Column(db.String(40), nullable=False, default="comprehensive")
    sum_insured = db.Column(db.Numeric(14, 2), nullable=False)
    premium_amount = db.Column(db.Numeric(12, 2), nullable=False)
    farmer_premium_share = db.Column(db.Numeric(12, 2), nullable=False)
    subsidy_amount = db.Column(db.Numeric(12, 2), nullable=False, default=0.0)
    threshold_rainfall_deficit_pct = db.Column(db.Numeric(5, 2), nullable=False, default=30.0)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="active", index=True)

    farm = db.relationship("Farm")
    plot = db.relationship("FarmPlot")
    claims = db.relationship("InsuranceClaim", back_populates="policy", cascade="all, delete-orphan")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "plot_id": self.plot_id,
            "policy_number": self.policy_number,
            "insurer_name": self.insurer_name,
            "scheme_name": self.scheme_name,
            "crop_name": self.crop_name,
            "coverage_type": self.coverage_type,
            "sum_insured": float(self.sum_insured),
            "premium_amount": float(self.premium_amount),
            "farmer_premium_share": float(self.farmer_premium_share),
            "subsidy_amount": float(self.subsidy_amount),
            "threshold_rainfall_deficit_pct": float(self.threshold_rainfall_deficit_pct),
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "end_date": self.end_date.isoformat() if self.end_date else None,
            "status": self.status,
            "claims_count": len(self.claims),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class InsuranceClaim(TimestampMixin, db.Model):
    """Crop loss or weather-triggered insurance claim & payout settlement."""

    __tablename__ = "insurance_claims"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    policy_id = db.Column(
        BIGINT_PK, db.ForeignKey("crop_insurance_policies.id", ondelete="CASCADE"), nullable=False, index=True
    )
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    weather_advisory_id = db.Column(
        BIGINT_PK, db.ForeignKey("weather_advisories.id", ondelete="SET NULL"), nullable=True
    )
    finance_tx_id = db.Column(
        BIGINT_PK, db.ForeignKey("finance_transactions.id", ondelete="SET NULL"), nullable=True
    )
    filed_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    claim_number = db.Column(db.String(40), unique=True, nullable=False, index=True)
    loss_cause = db.Column(db.String(40), nullable=False, index=True)
    incident_date = db.Column(db.Date, nullable=False)
    estimated_yield_loss_pct = db.Column(db.Numeric(5, 2), nullable=False)
    claim_amount = db.Column(db.Numeric(14, 2), nullable=False)
    approved_payout = db.Column(db.Numeric(14, 2), nullable=True)
    status = db.Column(db.String(30), nullable=False, default="submitted", index=True)
    assessment_notes = db.Column(db.Text, nullable=True)
    settled_at = db.Column(db.DateTime, nullable=True)

    policy = db.relationship("CropInsurancePolicy", back_populates="claims")
    farm = db.relationship("Farm")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "policy_id": self.policy_id,
            "policy_number": self.policy.policy_number if self.policy else None,
            "farm_id": self.farm_id,
            "weather_advisory_id": self.weather_advisory_id,
            "finance_tx_id": self.finance_tx_id,
            "filed_by_id": self.filed_by_id,
            "claim_number": self.claim_number,
            "loss_cause": self.loss_cause,
            "incident_date": self.incident_date.isoformat() if self.incident_date else None,
            "estimated_yield_loss_pct": float(self.estimated_yield_loss_pct),
            "claim_amount": float(self.claim_amount),
            "approved_payout": float(self.approved_payout) if self.approved_payout is not None else None,
            "status": self.status,
            "assessment_notes": self.assessment_notes,
            "settled_at": self.settled_at.isoformat() if self.settled_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
