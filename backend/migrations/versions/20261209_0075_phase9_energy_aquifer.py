"""Phase 9 PR #120: Solar pump arrays, aquifer drawdown logs & net metering feed-ins.

Revision ID: 20261209_0075
Revises: 20261209_0074
Create Date: 2026-12-09
"""

from alembic import op
import sqlalchemy as sa


revision = "20261209_0075"
down_revision = "20261209_0074"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "solar_pump_arrays",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("managed_by_id", sa.BigInteger(), nullable=False),
        sa.Column("array_code", sa.String(length=40), nullable=False),
        sa.Column("rated_kwp", sa.Numeric(8, 2), nullable=False),
        sa.Column("pump_hp", sa.Numeric(6, 2), nullable=False),
        sa.Column("borewell_depth_m", sa.Numeric(7, 2), nullable=False, server_default="65"),
        sa.Column("mppt_efficiency_pct", sa.Numeric(5, 2), nullable=False, server_default="96.5"),
        sa.Column("grid_export_tariff_inr_kwh", sa.Numeric(6, 2), nullable=False, server_default="3.45"),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["managed_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("array_code", name="uq_solar_array_code"),
    )
    op.create_table(
        "aquifer_drawdown_logs",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("array_id", sa.BigInteger(), nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("log_date", sa.Date(), nullable=False),
        sa.Column("static_water_level_m", sa.Numeric(7, 2), nullable=False),
        sa.Column("pumping_water_level_m", sa.Numeric(7, 2), nullable=False),
        sa.Column("drawdown_m", sa.Numeric(7, 2), nullable=False),
        sa.Column("extraction_m3", sa.Numeric(10, 2), nullable=False),
        sa.Column("estimated_recharge_m3", sa.Numeric(10, 2), nullable=False, server_default="0"),
        sa.Column("sustainability_index", sa.Numeric(5, 2), nullable=False),
        sa.Column("stress_flag", sa.String(length=30), nullable=False, server_default="safe"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["array_id"], ["solar_pump_arrays.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "net_metering_feed_ins",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("array_id", sa.BigInteger(), nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("recorded_by_id", sa.BigInteger(), nullable=False),
        sa.Column("billing_date", sa.Date(), nullable=False),
        sa.Column("generated_kwh", sa.Numeric(10, 2), nullable=False),
        sa.Column("self_consumed_kwh", sa.Numeric(10, 2), nullable=False),
        sa.Column("exported_kwh", sa.Numeric(10, 2), nullable=False),
        sa.Column("feed_in_revenue_inr", sa.Numeric(12, 2), nullable=False),
        sa.Column("co2_avoided_kg", sa.Numeric(10, 2), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["array_id"], ["solar_pump_arrays.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["recorded_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("net_metering_feed_ins")
    op.drop_table("aquifer_drawdown_logs")
    op.drop_table("solar_pump_arrays")
