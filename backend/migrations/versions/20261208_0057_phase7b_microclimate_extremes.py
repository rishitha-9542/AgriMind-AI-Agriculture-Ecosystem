"""Phase 7B PR #71: Microclimate frost, heatwave & extreme threshold events table.

Revision ID: 20261208_0057
Revises: 20261208_0056
Create Date: 2026-12-08
"""

from alembic import op
import sqlalchemy as sa


revision = "20261208_0057"
down_revision = "20261208_0056"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "microclimate_threshold_events",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("detected_by_id", sa.BigInteger(), nullable=False),
        sa.Column("hazard_kind", sa.String(length=40), nullable=False),
        sa.Column("severity", sa.String(length=20), nullable=False, server_default="warning"),
        sa.Column("observed_value", sa.Numeric(precision=8, scale=2), nullable=False),
        sa.Column("threshold_value", sa.Numeric(precision=8, scale=2), nullable=False),
        sa.Column("source", sa.String(length=40), nullable=False, server_default="weather_observation"),
        sa.Column("mitigation_advice", sa.String(length=300), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="active"),
        sa.Column("detected_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["detected_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_microclimate_threshold_events_farm_id", "microclimate_threshold_events", ["farm_id"])
    op.create_index("ix_microclimate_threshold_events_hazard_kind", "microclimate_threshold_events", ["hazard_kind"])
    op.create_index("ix_microclimate_threshold_events_status", "microclimate_threshold_events", ["status"])
    op.create_index("ix_microclimate_threshold_events_detected_at", "microclimate_threshold_events", ["detected_at"])


def downgrade() -> None:
    op.drop_index("ix_microclimate_threshold_events_detected_at", table_name="microclimate_threshold_events")
    op.drop_index("ix_microclimate_threshold_events_status", table_name="microclimate_threshold_events")
    op.drop_index("ix_microclimate_threshold_events_hazard_kind", table_name="microclimate_threshold_events")
    op.drop_index("ix_microclimate_threshold_events_farm_id", table_name="microclimate_threshold_events")
    op.drop_table("microclimate_threshold_events")
