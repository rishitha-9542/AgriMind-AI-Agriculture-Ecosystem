"""Phase 7A PR #62: Agronomic anomaly detection flags table.

Revision ID: 20261208_0052
Revises: 20261208_0051
Create Date: 2026-12-08
"""

from alembic import op
import sqlalchemy as sa


revision = "20261208_0052"
down_revision = "20261208_0051"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "agronomic_anomaly_flags",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("plot_id", sa.BigInteger(), nullable=True),
        sa.Column("detected_by_id", sa.BigInteger(), nullable=False),
        sa.Column("domain", sa.String(length=40), nullable=False),
        sa.Column("metric_name", sa.String(length=80), nullable=False),
        sa.Column("observed_value", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("baseline_mean", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("z_score", sa.Numeric(precision=6, scale=2), nullable=False),
        sa.Column("severity", sa.String(length=20), nullable=False, server_default="watch"),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="open"),
        sa.Column("summary", sa.String(length=300), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["detected_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_agronomic_anomaly_flags_farm_id", "agronomic_anomaly_flags", ["farm_id"])
    op.create_index("ix_agronomic_anomaly_flags_plot_id", "agronomic_anomaly_flags", ["plot_id"])
    op.create_index("ix_agronomic_anomaly_flags_domain", "agronomic_anomaly_flags", ["domain"])
    op.create_index("ix_agronomic_anomaly_flags_status", "agronomic_anomaly_flags", ["status"])
    op.create_index("ix_agronomic_anomaly_flags_severity", "agronomic_anomaly_flags", ["severity"])


def downgrade() -> None:
    op.drop_index("ix_agronomic_anomaly_flags_severity", table_name="agronomic_anomaly_flags")
    op.drop_index("ix_agronomic_anomaly_flags_status", table_name="agronomic_anomaly_flags")
    op.drop_index("ix_agronomic_anomaly_flags_domain", table_name="agronomic_anomaly_flags")
    op.drop_index("ix_agronomic_anomaly_flags_plot_id", table_name="agronomic_anomaly_flags")
    op.drop_index("ix_agronomic_anomaly_flags_farm_id", table_name="agronomic_anomaly_flags")
    op.drop_table("agronomic_anomaly_flags")
