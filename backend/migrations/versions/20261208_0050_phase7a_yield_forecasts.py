"""Phase 7A crop yield quantile forecast table (crop_yield_forecasts).

Revision ID: 20261208_0050
Revises: 20261208_0049
Create Date: 2026-12-08 04:15:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20261208_0050"
down_revision = "20261208_0049"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "crop_yield_forecasts",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("plot_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("created_by_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("crop_name", sa.String(length=80), nullable=False),
        sa.Column("area_acres", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("p10_kg_per_acre", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("p50_kg_per_acre", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("p90_kg_per_acre", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("p50_total_kg", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("estimated_revenue_inr_p50", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("uncertainty_band_pct", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("factors_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_crop_yield_forecasts_farm_id", "crop_yield_forecasts", ["farm_id"])
    op.create_index("ix_crop_yield_forecasts_plot_id", "crop_yield_forecasts", ["plot_id"])
    op.create_index("ix_crop_yield_forecasts_created_by_id", "crop_yield_forecasts", ["created_by_id"])
    op.create_index("ix_crop_yield_forecasts_crop_name", "crop_yield_forecasts", ["crop_name"])


def downgrade():
    op.drop_index("ix_crop_yield_forecasts_crop_name", table_name="crop_yield_forecasts")
    op.drop_index("ix_crop_yield_forecasts_created_by_id", table_name="crop_yield_forecasts")
    op.drop_index("ix_crop_yield_forecasts_plot_id", table_name="crop_yield_forecasts")
    op.drop_index("ix_crop_yield_forecasts_farm_id", table_name="crop_yield_forecasts")
    op.drop_table("crop_yield_forecasts")
