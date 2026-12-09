"""Phase 9 PR #122: Agronomic field trial protocols, observations & ANOVA summaries.

Revision ID: 20261209_0076
Revises: 20261209_0075
Create Date: 2026-12-09
"""

from alembic import op
import sqlalchemy as sa


revision = "20261209_0076"
down_revision = "20261209_0075"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "agronomic_trial_protocols",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("lead_agronomist_id", sa.BigInteger(), nullable=False),
        sa.Column("trial_code", sa.String(length=40), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("crop_name", sa.String(length=60), nullable=False),
        sa.Column("design_type", sa.String(length=30), nullable=False, server_default="RCBD"),
        sa.Column("metric_unit", sa.String(length=30), nullable=False, server_default="kg_per_ha"),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["lead_agronomist_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("trial_code", name="uq_agronomic_trial_code"),
    )
    op.create_table(
        "trial_observation_metrics",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("trial_id", sa.BigInteger(), nullable=False),
        sa.Column("plot_id", sa.BigInteger(), nullable=True),
        sa.Column("treatment_name", sa.String(length=80), nullable=False),
        sa.Column("block_code", sa.String(length=30), nullable=False),
        sa.Column("yield_value", sa.Numeric(10, 3), nullable=False),
        sa.Column("lodging_pct", sa.Numeric(5, 2), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["trial_id"], ["agronomic_trial_protocols.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "trial_statistical_summaries",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("trial_id", sa.BigInteger(), nullable=False),
        sa.Column("grand_mean", sa.Numeric(10, 3), nullable=False),
        sa.Column("f_statistic", sa.Numeric(8, 3), nullable=False),
        sa.Column("lsd_05", sa.Numeric(8, 3), nullable=False),
        sa.Column("cv_pct", sa.Numeric(6, 2), nullable=False),
        sa.Column("winning_treatment", sa.String(length=80), nullable=False),
        sa.Column("rankings_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["trial_id"], ["agronomic_trial_protocols.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("trial_statistical_summaries")
    op.drop_table("trial_observation_metrics")
    op.drop_table("agronomic_trial_protocols")
