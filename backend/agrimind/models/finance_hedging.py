"""Cashflow VaR-95% spot vs forward-contract hedging plan model."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class CashflowHedgePlan(TimestampMixin, db.Model):
    """Stores downside VaR-95% floor comparisons for hedged vs unhedged harvest cashflows."""

    __tablename__ = "cashflow_hedge_plans"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    forecast_id = db.Column(
        BIGINT_PK,
        db.ForeignKey("financial_forecasts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    created_by_id = db.Column(
        BIGINT_PK,
        db.ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    plan_code = db.Column(db.String(40), nullable=False, unique=True)
    crop_name = db.Column(db.String(100), nullable=False)
    hedge_ratio_pct = db.Column(db.Float, nullable=False, default=50.0)
    forward_lock_price_per_kg = db.Column(db.Float, nullable=False)
    expected_spot_price_per_kg = db.Column(db.Float, nullable=False)
    spot_volatility_pct = db.Column(db.Float, nullable=False, default=14.0)
    unhedged_var95_floor = db.Column(db.Float, nullable=False)
    hedged_var95_floor = db.Column(db.Float, nullable=False)
    downside_protection_gain = db.Column(db.Float, nullable=False)
    recommended_action = db.Column(db.String(60), nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "forecast_id": self.forecast_id,
            "created_by_id": self.created_by_id,
            "plan_code": self.plan_code,
            "crop_name": self.crop_name,
            "hedge_ratio_pct": self.hedge_ratio_pct,
            "forward_lock_price_per_kg": self.forward_lock_price_per_kg,
            "expected_spot_price_per_kg": self.expected_spot_price_per_kg,
            "spot_volatility_pct": self.spot_volatility_pct,
            "unhedged_var95_floor": self.unhedged_var95_floor,
            "hedged_var95_floor": self.hedged_var95_floor,
            "downside_protection_gain": self.downside_protection_gain,
            "recommended_action": self.recommended_action,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
