"""Phase 6 mobile field sync batches and offline captures.

Revision ID: 20261208_0045
Revises: 20261208_0044
Create Date: 2026-12-08 03:00:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20261208_0045"
down_revision = "20261208_0044"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "mobile_field_sync_batches",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("device_label", sa.String(length=100), nullable=False),
        sa.Column("batch_uuid", sa.String(length=64), nullable=False),
        sa.Column("received_items_count", sa.Integer(), nullable=False),
        sa.Column("applied_items_count", sa.Integer(), nullable=False),
        sa.Column("duplicate_skipped_count", sa.Integer(), nullable=False),
        sa.Column("failed_items_count", sa.Integer(), nullable=False),
        sa.Column("synced_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("batch_uuid", name="uq_mobile_sync_batch_uuid"),
    )
    op.create_index("ix_mobile_field_sync_batches_user_id", "mobile_field_sync_batches", ["user_id"])
    op.create_index("ix_mobile_field_sync_batches_batch_uuid", "mobile_field_sync_batches", ["batch_uuid"])
    op.create_index("ix_mobile_field_sync_batches_synced_at", "mobile_field_sync_batches", ["synced_at"])

    op.create_table(
        "field_quick_captures",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), autoincrement=True, nullable=False),
        sa.Column("batch_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("user_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("farm_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("plot_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=True),
        sa.Column("offline_client_id", sa.String(length=80), nullable=False),
        sa.Column("capture_type", sa.String(length=40), nullable=False),
        sa.Column("captured_at", sa.DateTime(), nullable=False),
        sa.Column("latitude", sa.Numeric(precision=9, scale=6), nullable=True),
        sa.Column("longitude", sa.Numeric(precision=9, scale=6), nullable=True),
        sa.Column("payload_json", sa.JSON(), nullable=False),
        sa.Column("sync_status", sa.String(length=20), nullable=False),
        sa.Column("target_entity_type", sa.String(length=60), nullable=True),
        sa.Column("target_entity_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=True),
        sa.Column("notes", sa.String(length=300), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["batch_id"], ["mobile_field_sync_batches.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "offline_client_id", name="uq_field_capture_user_client"),
    )
    op.create_index("ix_field_quick_captures_batch_id", "field_quick_captures", ["batch_id"])
    op.create_index("ix_field_quick_captures_user_id", "field_quick_captures", ["user_id"])
    op.create_index("ix_field_quick_captures_farm_id", "field_quick_captures", ["farm_id"])
    op.create_index("ix_field_quick_captures_plot_id", "field_quick_captures", ["plot_id"])
    op.create_index("ix_field_quick_captures_capture_type", "field_quick_captures", ["capture_type"])
    op.create_index("ix_field_quick_captures_sync_status", "field_quick_captures", ["sync_status"])


def downgrade():
    op.drop_index("ix_field_quick_captures_sync_status", table_name="field_quick_captures")
    op.drop_index("ix_field_quick_captures_capture_type", table_name="field_quick_captures")
    op.drop_index("ix_field_quick_captures_plot_id", table_name="field_quick_captures")
    op.drop_index("ix_field_quick_captures_farm_id", table_name="field_quick_captures")
    op.drop_index("ix_field_quick_captures_user_id", table_name="field_quick_captures")
    op.drop_index("ix_field_quick_captures_batch_id", table_name="field_quick_captures")
    op.drop_table("field_quick_captures")

    op.drop_index("ix_mobile_field_sync_batches_synced_at", table_name="mobile_field_sync_batches")
    op.drop_index("ix_mobile_field_sync_batches_batch_uuid", table_name="mobile_field_sync_batches")
    op.drop_index("ix_mobile_field_sync_batches_user_id", table_name="mobile_field_sync_batches")
    op.drop_table("mobile_field_sync_batches")
