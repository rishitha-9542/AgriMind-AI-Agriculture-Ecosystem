"""Phase 6 Financial Cashflow Forecasts & Stress Scenarios migration."""

import sqlalchemy as sa
from alembic import op

revision = "20261208_0037"
down_revision = "20261208_0036"
branch_labels = None
depends_on = None


def _table_kwargs():
    bind = op.get_bind()
    if bind.dialect.name == "mysql":
        return {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_unicode_ci"}
    return {}


def upgrade():
    pk_type = sa.BigInteger().with_variant(sa.Integer(), "sqlite")

    op.create_table(
        "financial_forecasts",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("farm_id", pk_type, nullable=False),
        sa.Column("created_by_id", pk_type, nullable=False),
        sa.Column("forecast_name", sa.String(140), nullable=False),
        sa.Column("start_month", sa.String(7), nullable=False),
        sa.Column("horizon_months", sa.Integer(), nullable=False, server_default="6"),
        sa.Column("opening_cash_balance", sa.Numeric(14, 2), nullable=False, server_default="0.00"),
        sa.Column("include_active_loans", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("include_rotation_plans", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("baseline_net_cashflow", sa.Numeric(14, 2), nullable=False, server_default="0.00"),
        sa.Column("lowest_projected_balance", sa.Numeric(14, 2), nullable=False, server_default="0.00"),
        sa.Column("liquidity_gap_months", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("risk_grade", sa.String(30), nullable=False, server_default="healthy"),
        sa.Column("monthly_projections_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_financial_forecasts"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_fin_forecast_farm", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], name="fk_fin_forecast_user", ondelete="RESTRICT"),
        **_table_kwargs(),
    )
    op.create_index("ix_financial_forecasts_farm_id", "financial_forecasts", ["farm_id"])
    op.create_index("ix_financial_forecasts_risk_grade", "financial_forecasts", ["risk_grade"])

    op.create_table(
        "forecast_scenarios",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("forecast_id", pk_type, nullable=False),
        sa.Column("created_by_id", pk_type, nullable=False),
        sa.Column("scenario_name", sa.String(120), nullable=False),
        sa.Column("yield_shock_pct", sa.Numeric(6, 2), nullable=False, server_default="0.00"),
        sa.Column("price_shock_pct", sa.Numeric(6, 2), nullable=False, server_default="0.00"),
        sa.Column("input_cost_shock_pct", sa.Numeric(6, 2), nullable=False, server_default="0.00"),
        sa.Column("projected_ending_balance", sa.Numeric(14, 2), nullable=False),
        sa.Column("min_cash_balance", sa.Numeric(14, 2), nullable=False),
        sa.Column("debt_service_coverage_ratio", sa.Numeric(6, 2), nullable=False, server_default="0.00"),
        sa.Column("monthly_series_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_forecast_scenarios"),
        sa.ForeignKeyConstraint(
            ["forecast_id"], ["financial_forecasts.id"], name="fk_forecast_scen_parent", ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], name="fk_forecast_scen_user", ondelete="RESTRICT"),
        **_table_kwargs(),
    )
    op.create_index("ix_forecast_scenarios_forecast_id", "forecast_scenarios", ["forecast_id"])


def downgrade():
    op.drop_index("ix_forecast_scenarios_forecast_id", table_name="forecast_scenarios")
    op.drop_table("forecast_scenarios")

    op.drop_index("ix_financial_forecasts_risk_grade", table_name="financial_forecasts")
    op.drop_index("ix_financial_forecasts_farm_id", table_name="financial_forecasts")
    op.drop_table("financial_forecasts")
