"""Phase 7B PR #74: Edge LoRaWAN/MQTT gateway store-and-forward sync ledger table.

Revision ID: 20261208_0060
Revises: 20261208_0059
Create Date: 2026-12-08
"""

from alembic import op
import sqlalchemy as sa


revision = "20261208_0060"
down_revision = "20261208_0059"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "iot_edge_gateway_syncs",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("synced_by_id", sa.BigInteger(), nullable=False),
        sa.Column("gateway_uid", sa.String(length=64), nullable=False),
        sa.Column("sync_batch_uid", sa.String(length=80), nullable=False),
        sa.Column("packets_received", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("packets_ingested", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("anomalies_detected", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("avg_rssi_dbm", sa.Integer(), nullable=True),
        sa.Column("latency_ms", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="completed"),
        sa.Column("synced_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["synced_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("sync_batch_uid", name="uq_iot_gateway_sync_batch_uid"),
    )
    op.create_index("ix_iot_edge_gateway_syncs_farm_id", "iot_edge_gateway_syncs", ["farm_id"])
    op.create_index("ix_iot_edge_gateway_syncs_gateway_uid", "iot_edge_gateway_syncs", ["gateway_uid"])
    op.create_index("ix_iot_edge_gateway_syncs_synced_at", "iot_edge_gateway_syncs", ["synced_at"])


def downgrade() -> None:
    op.drop_index("ix_iot_edge_gateway_syncs_synced_at", table_name="iot_edge_gateway_syncs")
    op.drop_index("ix_iot_edge_gateway_syncs_gateway_uid", table_name="iot_edge_gateway_syncs")
    op.drop_index("ix_iot_edge_gateway_syncs_farm_id", table_name="iot_edge_gateway_syncs")
    op.drop_table("iot_edge_gateway_syncs")
