"""ORM models for Agricultural Credit / KCC Loans and EMI Repayments."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class FarmLoan(TimestampMixin, db.Model):
    """Agricultural crop loan, KCC limit, or term finance facility for a farm."""

    __tablename__ = "farm_loans"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    loan_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    lender_name = db.Column(db.String(140), nullable=False)
    loan_type = db.Column(db.String(40), nullable=False, default="crop_kcc", index=True)
    principal_amount = db.Column(db.Numeric(14, 2), nullable=False)
    interest_rate_pct = db.Column(db.Numeric(5, 2), nullable=False, default=7.0)
    tenure_months = db.Column(db.Integer, nullable=False, default=12)
    monthly_emi = db.Column(db.Numeric(12, 2), nullable=False)
    outstanding_principal = db.Column(db.Numeric(14, 2), nullable=False)
    disbursement_date = db.Column(db.Date, nullable=False, index=True)
    maturity_date = db.Column(db.Date, nullable=True)
    status = db.Column(db.String(30), nullable=False, default="active", index=True)
    purpose = db.Column(db.String(200), nullable=True)

    farm = db.relationship("Farm", foreign_keys=[farm_id])
    created_by = db.relationship("User", foreign_keys=[created_by_id])
    repayments = db.relationship(
        "FarmLoanRepayment",
        back_populates="loan",
        cascade="all, delete-orphan",
        order_by="FarmLoanRepayment.payment_date.desc(), FarmLoanRepayment.id.desc()",
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "loan_code": self.loan_code,
            "lender_name": self.lender_name,
            "loan_type": self.loan_type,
            "principal_amount": float(self.principal_amount),
            "interest_rate_pct": float(self.interest_rate_pct),
            "tenure_months": self.tenure_months,
            "monthly_emi": float(self.monthly_emi),
            "outstanding_principal": float(self.outstanding_principal),
            "disbursement_date": self.disbursement_date.isoformat() if self.disbursement_date else None,
            "maturity_date": self.maturity_date.isoformat() if self.maturity_date else None,
            "status": self.status,
            "purpose": self.purpose,
            "repayment_count": len(self.repayments),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class FarmLoanRepayment(TimestampMixin, db.Model):
    """Principal + interest installment payment recorded against a FarmLoan."""

    __tablename__ = "farm_loan_repayments"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    loan_id = db.Column(BIGINT_PK, db.ForeignKey("farm_loans.id", ondelete="CASCADE"), nullable=False, index=True)
    recorded_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    payment_date = db.Column(db.Date, nullable=False, index=True)
    amount_paid = db.Column(db.Numeric(12, 2), nullable=False)
    principal_component = db.Column(db.Numeric(12, 2), nullable=False)
    interest_component = db.Column(db.Numeric(12, 2), nullable=False)
    payment_method = db.Column(db.String(30), nullable=False, default="bank_transfer")
    reference_no = db.Column(db.String(100), nullable=True)

    loan = db.relationship("FarmLoan", back_populates="repayments")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "loan_id": self.loan_id,
            "payment_date": self.payment_date.isoformat() if self.payment_date else None,
            "amount_paid": float(self.amount_paid),
            "principal_component": float(self.principal_component),
            "interest_component": float(self.interest_component),
            "payment_method": self.payment_method,
            "reference_no": self.reference_no,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
