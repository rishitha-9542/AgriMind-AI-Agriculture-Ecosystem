"""Phase 7C PR #81: Cashflow VaR-95% spot vs forward hedging plans table.

Revision ID: 20261208_0064
Revises: 20261208_0063
Create Date: 2026-12-08
"""

from alembic import op
import sqlalchemy as sa


revision = "20261208_0064"
down_revision = "20261208_0063"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "cashflow_hedge_plans",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("forecast_id", sa.BigInteger(), nullable=False),
        sa.Column("created_by_id", sa.BigInteger(), nullable=False),
        sa.Column("plan_code", sa.String(length=40), nullable=False),
        sa.Column("crop_name", sa.String(length=100), nullable=False),
        sa.Column("hedge_ratio_pct", sa.Float(), nullable=False, server_default="50.0"),
        sa.Column("forward_lock_price_per_kg", sa.Float(), nullable=False),
        sa.Column("expected_spot_price_per_kg", sa.Float(), nullable=False),
        sa.Column("spot_volatility_pct", sa.Float(), nullable=False, server_default="14.0"),
        sa.Column("unhedged_var95_floor", sa.Float(), nullable=False),
        sa.Column("hedged_var95_floor", sa.Float(), nullable=False),
        sa.Column("downside_protection_gain", sa.Float(), nullable=False),
        sa.Column("recommended_action", sa.String(length=60), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["forecast_id"], ["financial_forecasts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("plan_code", name="uq_cashflow_hedge_plan_code"),
    )
    op.create_index("ix_cashflow_hedge_plans_forecast_id", "cashflow_hedge_plans", ["forecast_id"])


def downgrade() -> None:
    op.drop_index("ix_cashflow_hedge_plans_forecast_id", table_name="cashflow_hedge_plans")
    op.drop_table("cashflow_hedge_plans")
