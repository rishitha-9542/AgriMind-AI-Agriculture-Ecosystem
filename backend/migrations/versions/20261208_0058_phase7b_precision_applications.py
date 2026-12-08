"""Phase 7B PR #72: Precision VRA closed-loop as-applied application logs table.

Revision ID: 20261208_0058
Revises: 20261208_0057
Create Date: 2026-12-08
"""

from alembic import op
import sqlalchemy as sa


revision = "20261208_0058"
down_revision = "20261208_0057"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "precision_application_logs",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("prescription_id", sa.BigInteger(), nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("plot_id", sa.BigInteger(), nullable=False),
        sa.Column("zone_id", sa.BigInteger(), nullable=False),
        sa.Column("applied_by_id", sa.BigInteger(), nullable=False),
        sa.Column("planned_quantity", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("actual_quantity", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("variance_pct", sa.Numeric(precision=6, scale=2), nullable=False, server_default="0.00"),
        sa.Column("applicator_speed_kmh", sa.Numeric(precision=5, scale=2), nullable=False, server_default="6.50"),
        sa.Column("swath_accuracy_m", sa.Numeric(precision=5, scale=2), nullable=False, server_default="0.40"),
        sa.Column("gps_track_status", sa.String(length=30), nullable=False, server_default="verified"),
        sa.Column("applied_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["prescription_id"], ["variable_rate_prescriptions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["zone_id"], ["plot_geo_zones.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["applied_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_precision_application_logs_prescription_id", "precision_application_logs", ["prescription_id"])
    op.create_index("ix_precision_application_logs_plot_id", "precision_application_logs", ["plot_id"])
    op.create_index("ix_precision_application_logs_gps_track_status", "precision_application_logs", ["gps_track_status"])


def downgrade() -> None:
    op.drop_index("ix_precision_application_logs_gps_track_status", table_name="precision_application_logs")
    op.drop_index("ix_precision_application_logs_plot_id", table_name="precision_application_logs")
    op.drop_index("ix_precision_application_logs_prescription_id", table_name="precision_application_logs")
    op.drop_table("precision_application_logs")
