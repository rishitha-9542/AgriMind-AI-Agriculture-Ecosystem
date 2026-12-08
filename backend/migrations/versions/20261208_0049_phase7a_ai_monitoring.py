"""Phase 7A ML model health monitoring snapshots table.

Revision ID: 20261208_0049
Revises: 20261208_0048
Create Date: 2026-12-08 04:00:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20261208_0049"
down_revision = "20261208_0048"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "ml_model_health_snapshots",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), autoincrement=True, nullable=False),
        sa.Column("ml_model_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("captured_by_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=True),
        sa.Column("task_type", sa.String(length=50), nullable=False),
        sa.Column("model_version", sa.String(length=40), nullable=False),
        sa.Column("predictions_total", sa.Integer(), nullable=False),
        sa.Column("avg_confidence", sa.Numeric(precision=5, scale=4), nullable=False),
        sa.Column("low_confidence_count", sa.Integer(), nullable=False),
        sa.Column("low_confidence_rate_pct", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("health_status", sa.String(length=30), nullable=False),
        sa.Column("artifact_verified", sa.Boolean(), nullable=False),
        sa.Column("snapshot_meta_json", sa.JSON(), nullable=False),
        sa.Column("captured_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["captured_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["ml_model_id"], ["ml_models.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ml_model_health_snapshots_ml_model_id", "ml_model_health_snapshots", ["ml_model_id"])
    op.create_index("ix_ml_model_health_snapshots_captured_by_id", "ml_model_health_snapshots", ["captured_by_id"])
    op.create_index("ix_ml_model_health_snapshots_task_type", "ml_model_health_snapshots", ["task_type"])
    op.create_index("ix_ml_model_health_snapshots_health_status", "ml_model_health_snapshots", ["health_status"])
    op.create_index("ix_ml_model_health_snapshots_captured_at", "ml_model_health_snapshots", ["captured_at"])


def downgrade():
    op.drop_index("ix_ml_model_health_snapshots_captured_at", table_name="ml_model_health_snapshots")
    op.drop_index("ix_ml_model_health_snapshots_health_status", table_name="ml_model_health_snapshots")
    op.drop_index("ix_ml_model_health_snapshots_task_type", table_name="ml_model_health_snapshots")
    op.drop_index("ix_ml_model_health_snapshots_captured_by_id", table_name="ml_model_health_snapshots")
    op.drop_index("ix_ml_model_health_snapshots_ml_model_id", table_name="ml_model_health_snapshots")
    op.drop_table("ml_model_health_snapshots")
