"""ORM models for Farm Finance Ledger and Seasonal Expense Budgets."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class FinanceTransaction(TimestampMixin, db.Model):
    """Farm/plot/crop income and expense transaction entry."""

    __tablename__ = "finance_transactions"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="SET NULL"), nullable=True, index=True)
    recorded_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    ledger_code = db.Column(db.String(50), unique=True, nullable=False, index=True)
    entry_type = db.Column(db.String(20), nullable=False, index=True)
    category = db.Column(db.String(40), nullable=False, index=True)
    crop_name = db.Column(db.String(80), nullable=True, index=True)
    season = db.Column(db.String(40), nullable=True, index=True)

    transaction_date = db.Column(db.Date, nullable=False, index=True)
    amount = db.Column(db.Numeric(14, 2), nullable=False)
    payment_method = db.Column(db.String(30), nullable=False, default="upi")
    counterparty = db.Column(db.String(150), nullable=True)
    reference_no = db.Column(db.String(100), nullable=True)
    description = db.Column(db.Text, nullable=True)

    farm = db.relationship("Farm", foreign_keys=[farm_id])
    plot = db.relationship("FarmPlot", foreign_keys=[plot_id])
    recorded_by = db.relationship("User", foreign_keys=[recorded_by_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "plot_id": self.plot_id,
            "plot_name": self.plot.name if self.plot else None,
            "recorded_by_id": self.recorded_by_id,
            "recorded_by_name": self.recorded_by.full_name if self.recorded_by else None,
            "ledger_code": self.ledger_code,
            "entry_type": self.entry_type,
            "category": self.category,
            "crop_name": self.crop_name,
            "season": self.season,
            "transaction_date": self.transaction_date.isoformat() if self.transaction_date else None,
            "amount": float(self.amount),
            "payment_method": self.payment_method,
            "counterparty": self.counterparty,
            "reference_no": self.reference_no,
            "description": self.description,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class FarmExpenseBudget(TimestampMixin, db.Model):
    """Seasonal cost budget allocation by category for a farm."""

    __tablename__ = "farm_expense_budgets"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    season = db.Column(db.String(40), nullable=False, index=True)
    category = db.Column(db.String(40), nullable=False, index=True)
    allocated_amount = db.Column(db.Numeric(14, 2), nullable=False)
    notes = db.Column(db.Text, nullable=True)

    farm = db.relationship("Farm", foreign_keys=[farm_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "season": self.season,
            "category": self.category,
            "allocated_amount": float(self.allocated_amount),
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
