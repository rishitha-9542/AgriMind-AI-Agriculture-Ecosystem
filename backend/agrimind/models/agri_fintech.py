"""Phase 9 Agri-Fintech Electronic Warehouse Receipts (e-NWR) & Pledge Loans ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class ElectronicWarehouseReceipt(TimestampMixin, db.Model):
    """Negotiable electronic warehouse receipt backed by stored harvest lot."""

    __tablename__ = "electronic_warehouse_receipts"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    issued_to_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    enwr_number = db.Column(db.String(50), unique=True, nullable=False, index=True)
    commodity = db.Column(db.String(80), nullable=False, index=True)
    quality_grade = db.Column(db.String(40), nullable=False, default="Grade A")
    quantity_quintals = db.Column(db.Numeric(10, 2), nullable=False)
    benchmark_price_inr_qtl = db.Column(db.Numeric(10, 2), nullable=False)
    market_valuation_inr = db.Column(db.Numeric(14, 2), nullable=False)
    warehouse_name = db.Column(db.String(140), nullable=False)
    pledge_status = db.Column(db.String(30), nullable=False, default="unencumbered", index=True)
    expiry_date = db.Column(db.Date, nullable=False)

    farm = db.relationship("Farm", foreign_keys=[farm_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "enwr_number": self.enwr_number,
            "commodity": self.commodity,
            "quality_grade": self.quality_grade,
            "quantity_quintals": float(self.quantity_quintals),
            "benchmark_price_inr_qtl": float(self.benchmark_price_inr_qtl),
            "market_valuation_inr": float(self.market_valuation_inr),
            "warehouse_name": self.warehouse_name,
            "pledge_status": self.pledge_status,
            "expiry_date": self.expiry_date.isoformat() if self.expiry_date else None,
        }


class PledgeLoanDrawdown(TimestampMixin, db.Model):
    """Post-harvest collateralized pledge loan with real-time LTV & margin call tracking."""

    __tablename__ = "pledge_loan_drawdowns"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    enwr_id = db.Column(BIGINT_PK, db.ForeignKey("electronic_warehouse_receipts.id", ondelete="CASCADE"), nullable=False, index=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    borrower_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    loan_account_no = db.Column(db.String(50), unique=True, nullable=False, index=True)
    lender_name = db.Column(db.String(120), nullable=False)
    principal_inr = db.Column(db.Numeric(14, 2), nullable=False)
    outstanding_inr = db.Column(db.Numeric(14, 2), nullable=False)
    interest_rate_pct = db.Column(db.Numeric(5, 2), nullable=False, default=7.0)
    current_ltv_pct = db.Column(db.Numeric(5, 2), nullable=False)
    margin_call_triggered = db.Column(db.Boolean, nullable=False, default=False)
    status = db.Column(db.String(30), nullable=False, default="active", index=True)

    enwr = db.relationship("ElectronicWarehouseReceipt", foreign_keys=[enwr_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "enwr_id": self.enwr_id,
            "enwr_number": self.enwr.enwr_number if self.enwr else None,
            "farm_id": self.farm_id,
            "loan_account_no": self.loan_account_no,
            "lender_name": self.lender_name,
            "principal_inr": float(self.principal_inr),
            "outstanding_inr": float(self.outstanding_inr),
            "interest_rate_pct": float(self.interest_rate_pct),
            "current_ltv_pct": float(self.current_ltv_pct),
            "margin_call_triggered": self.margin_call_triggered,
            "status": self.status,
        }


class CropInputCreditLine(TimestampMixin, db.Model):
    """Seasonal input-financing credit line (BNPL for seeds/fertilizer) per farm."""

    __tablename__ = "crop_input_credit_lines"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    borrower_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    credit_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    sanctioned_limit_inr = db.Column(db.Numeric(14, 2), nullable=False)
    utilized_inr = db.Column(db.Numeric(14, 2), nullable=False, default=0.0)
    season_label = db.Column(db.String(40), nullable=False)
    status = db.Column(db.String(30), nullable=False, default="active")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "credit_code": self.credit_code,
            "sanctioned_limit_inr": float(self.sanctioned_limit_inr),
            "utilized_inr": float(self.utilized_inr),
            "available_inr": round(float(self.sanctioned_limit_inr) - float(self.utilized_inr), 2),
            "season_label": self.season_label,
            "status": self.status,
        }
