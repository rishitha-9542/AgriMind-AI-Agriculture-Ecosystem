"""Phase 6 Multi-Horizon Cashflow Forecasting & Liquidity Stress Scenario ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class FinancialForecast(TimestampMixin, db.Model):
    """Saved multi-month working capital & seasonal cashflow forecast for a farm."""

    __tablename__ = "financial_forecasts"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    forecast_name = db.Column(db.String(140), nullable=False)
    start_month = db.Column(db.String(7), nullable=False)
    horizon_months = db.Column(db.Integer, nullable=False, default=6)
    opening_cash_balance = db.Column(db.Numeric(14, 2), nullable=False, default=0.0)
    include_active_loans = db.Column(db.Boolean, nullable=False, default=True)
    include_rotation_plans = db.Column(db.Boolean, nullable=False, default=True)
    baseline_net_cashflow = db.Column(db.Numeric(14, 2), nullable=False, default=0.0)
    lowest_projected_balance = db.Column(db.Numeric(14, 2), nullable=False, default=0.0)
    liquidity_gap_months = db.Column(db.Integer, nullable=False, default=0)
    risk_grade = db.Column(db.String(30), nullable=False, default="healthy", index=True)
    monthly_projections_json = db.Column(db.JSON, nullable=False)

    farm = db.relationship("Farm")
    scenarios = db.relationship(
        "ForecastScenario",
        back_populates="forecast",
        cascade="all, delete-orphan",
        order_by="ForecastScenario.created_at.desc()",
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "created_by_id": self.created_by_id,
            "forecast_name": self.forecast_name,
            "start_month": self.start_month,
            "horizon_months": self.horizon_months,
            "opening_cash_balance": float(self.opening_cash_balance),
            "include_active_loans": self.include_active_loans,
            "include_rotation_plans": self.include_rotation_plans,
            "baseline_net_cashflow": float(self.baseline_net_cashflow),
            "lowest_projected_balance": float(self.lowest_projected_balance),
            "liquidity_gap_months": self.liquidity_gap_months,
            "risk_grade": self.risk_grade,
            "monthly_projections": self.monthly_projections_json or [],
            "scenarios": [s.to_dict() for s in self.scenarios],
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class ForecastScenario(TimestampMixin, db.Model):
    """Sensitivity stress-test run linked to a baseline FinancialForecast."""

    __tablename__ = "forecast_scenarios"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    forecast_id = db.Column(
        BIGINT_PK, db.ForeignKey("financial_forecasts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    scenario_name = db.Column(db.String(120), nullable=False)
    yield_shock_pct = db.Column(db.Numeric(6, 2), nullable=False, default=0.0)
    price_shock_pct = db.Column(db.Numeric(6, 2), nullable=False, default=0.0)
    input_cost_shock_pct = db.Column(db.Numeric(6, 2), nullable=False, default=0.0)
    projected_ending_balance = db.Column(db.Numeric(14, 2), nullable=False)
    min_cash_balance = db.Column(db.Numeric(14, 2), nullable=False)
    debt_service_coverage_ratio = db.Column(db.Numeric(6, 2), nullable=False, default=0.0)
    monthly_series_json = db.Column(db.JSON, nullable=False)

    forecast = db.relationship("FinancialForecast", back_populates="scenarios")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "forecast_id": self.forecast_id,
            "created_by_id": self.created_by_id,
            "scenario_name": self.scenario_name,
            "yield_shock_pct": float(self.yield_shock_pct),
            "price_shock_pct": float(self.price_shock_pct),
            "input_cost_shock_pct": float(self.input_cost_shock_pct),
            "projected_ending_balance": float(self.projected_ending_balance),
            "min_cash_balance": float(self.min_cash_balance),
            "debt_service_coverage_ratio": float(self.debt_service_coverage_ratio),
            "monthly_series": self.monthly_series_json or [],
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
