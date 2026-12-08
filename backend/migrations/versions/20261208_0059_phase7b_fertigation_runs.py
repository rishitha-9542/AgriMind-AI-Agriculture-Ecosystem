"""Phase 7B PR #73: Smart fertigation EC/pH recipe injection runs table.

Revision ID: 20261208_0059
Revises: 20261208_0058
Create Date: 2026-12-08
"""

from alembic import op
import sqlalchemy as sa


revision = "20261208_0059"
down_revision = "20261208_0058"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "fertigation_recipe_runs",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("plot_id", sa.BigInteger(), nullable=False),
        sa.Column("fertilizer_item_id", sa.BigInteger(), nullable=True),
        sa.Column("created_by_id", sa.BigInteger(), nullable=False),
        sa.Column("recipe_name", sa.String(length=120), nullable=False),
        sa.Column("crop_stage", sa.String(length=40), nullable=False, server_default="vegetative"),
        sa.Column("target_ec_ds_m", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("target_ph", sa.Numeric(precision=4, scale=2), nullable=False),
        sa.Column("observed_ec_ds_m", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column("observed_ph", sa.Numeric(precision=4, scale=2), nullable=True),
        sa.Column("tank_volume_liters", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("concentrate_kg", sa.Numeric(precision=8, scale=2), nullable=False),
        sa.Column("dilution_ratio_str", sa.String(length=40), nullable=False, server_default="1:100"),
        sa.Column("ec_deviation_status", sa.String(length=30), nullable=False, server_default="optimal"),
        sa.Column("injected_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["fertilizer_item_id"], ["fertilizer_inventory_items.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_fertigation_recipe_runs_farm_id", "fertigation_recipe_runs", ["farm_id"])
    op.create_index("ix_fertigation_recipe_runs_plot_id", "fertigation_recipe_runs", ["plot_id"])
    op.create_index("ix_fertigation_recipe_runs_ec_deviation_status", "fertigation_recipe_runs", ["ec_deviation_status"])
    op.create_index("ix_fertigation_recipe_runs_injected_at", "fertigation_recipe_runs", ["injected_at"])


def downgrade() -> None:
    op.drop_index("ix_fertigation_recipe_runs_injected_at", table_name="fertigation_recipe_runs")
    op.drop_index("ix_fertigation_recipe_runs_ec_deviation_status", table_name="fertigation_recipe_runs")
    op.drop_index("ix_fertigation_recipe_runs_plot_id", table_name="fertigation_recipe_runs")
    op.drop_index("ix_fertigation_recipe_runs_farm_id", table_name="fertigation_recipe_runs")
    op.drop_table("fertigation_recipe_runs")
