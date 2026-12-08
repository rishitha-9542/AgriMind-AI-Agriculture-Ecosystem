"""Farm creditworthiness and bankability scoring report model."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin, utcnow


class FarmCreditScoreReport(TimestampMixin, db.Model):
    """Persists 0-1000 farm credit scores computed across income, loans, contracts, and insurance."""

    __tablename__ = "farm_credit_score_reports"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(
        BIGINT_PK,
        db.ForeignKey("farms.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    computed_by_id = db.Column(
        BIGINT_PK,
        db.ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    report_code = db.Column(db.String(40), nullable=False, unique=True)
    credit_score = db.Column(db.Integer, nullable=False)
    risk_grade = db.Column(db.String(16), nullable=False)
    recommended_credit_limit = db.Column(db.Float, nullable=False)
    debt_service_coverage_ratio = db.Column(db.Float, nullable=False)
    income_stability_score = db.Column(db.Float, nullable=False)
    repayment_history_score = db.Column(db.Float, nullable=False)
    contract_coverage_score = db.Column(db.Float, nullable=False)
    insurance_protection_score = db.Column(db.Float, nullable=False)
    factor_breakdown_json = db.Column(db.JSON, nullable=False, default=dict)
    scored_at = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)

    farm = db.relationship("Farm", foreign_keys=[farm_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "computed_by_id": self.computed_by_id,
            "report_code": self.report_code,
            "credit_score": self.credit_score,
            "risk_grade": self.risk_grade,
            "recommended_credit_limit": self.recommended_credit_limit,
            "debt_service_coverage_ratio": self.debt_service_coverage_ratio,
            "income_stability_score": self.income_stability_score,
            "repayment_history_score": self.repayment_history_score,
            "contract_coverage_score": self.contract_coverage_score,
            "insurance_protection_score": self.insurance_protection_score,
            "factor_breakdown": dict(self.factor_breakdown_json or {}),
            "scored_at": self.scored_at.isoformat() if self.scored_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
