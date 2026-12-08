"""Phase 7C PR #82: Enterprise tenant usage metering snapshots table.

Revision ID: 20261208_0065
Revises: 20261208_0064
Create Date: 2026-12-08
"""

from alembic import op
import sqlalchemy as sa


revision = "20261208_0065"
down_revision = "20261208_0064"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "tenant_usage_snapshots",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("quota_id", sa.BigInteger(), nullable=False),
        sa.Column("captured_by_id", sa.BigInteger(), nullable=False),
        sa.Column("snapshot_code", sa.String(length=40), nullable=False),
        sa.Column("tier_name", sa.String(length=60), nullable=False),
        sa.Column("farms_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("plots_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("iot_devices_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("users_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("ai_recommendations_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("disease_detections_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("storage_estimate_mb", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("peak_utilization_pct", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("breached_limits_json", sa.JSON(), nullable=False),
        sa.Column("captured_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["captured_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["quota_id"], ["organization_quotas.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("snapshot_code", name="uq_tenant_usage_snapshot_code"),
    )
    op.create_index("ix_tenant_usage_snapshots_captured_at", "tenant_usage_snapshots", ["captured_at"])
    op.create_index("ix_tenant_usage_snapshots_quota_id", "tenant_usage_snapshots", ["quota_id"])


def downgrade() -> None:
    op.drop_index("ix_tenant_usage_snapshots_quota_id", table_name="tenant_usage_snapshots")
    op.drop_index("ix_tenant_usage_snapshots_captured_at", table_name="tenant_usage_snapshots")
    op.drop_table("tenant_usage_snapshots")
