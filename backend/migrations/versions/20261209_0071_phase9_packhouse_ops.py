"""Phase 9 PR #112: Packhouse facilities, pre-cooling batches, telemetry, and FEFO manifests.

Revision ID: 20261209_0071
Revises: 20261209_0070
Create Date: 2026-12-09
"""

from alembic import op
import sqlalchemy as sa


revision = "20261209_0071"
down_revision = "20261209_0070"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "packhouse_facilities",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("managed_by_id", sa.BigInteger(), nullable=False),
        sa.Column("facility_code", sa.String(length=40), nullable=False),
        sa.Column("name", sa.String(length=140), nullable=False),
        sa.Column("chamber_count", sa.Integer(), nullable=False, server_default="2"),
        sa.Column("capacity_tonnes", sa.Numeric(10, 2), nullable=False),
        sa.Column("refrigerant_type", sa.String(length=40), nullable=False, server_default="R-717_Ammonia"),
        sa.Column("rated_cop", sa.Numeric(5, 2), nullable=False, server_default="3.2"),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="operational"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["managed_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("facility_code", name="uq_packhouse_facility_code"),
    )
    op.create_table(
        "precooling_batches",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("facility_id", sa.BigInteger(), nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("created_by_id", sa.BigInteger(), nullable=False),
        sa.Column("batch_code", sa.String(length=40), nullable=False),
        sa.Column("commodity", sa.String(length=60), nullable=False),
        sa.Column("mass_tonnes", sa.Numeric(9, 2), nullable=False),
        sa.Column("pulp_entry_temp_c", sa.Numeric(5, 2), nullable=False),
        sa.Column("target_core_temp_c", sa.Numeric(5, 2), nullable=False),
        sa.Column("cooling_method", sa.String(length=40), nullable=False, server_default="forced_air"),
        sa.Column("remaining_shelf_days", sa.Numeric(7, 2), nullable=False, server_default="14"),
        sa.Column("quality_score_pct", sa.Numeric(5, 2), nullable=False, server_default="95"),
        sa.Column("dispatch_priority", sa.String(length=30), nullable=False, server_default="normal"),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="cooling"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["facility_id"], ["packhouse_facilities.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("batch_code", name="uq_precooling_batch_code"),
    )
    op.create_table(
        "cold_chamber_telemetry",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("facility_id", sa.BigInteger(), nullable=False),
        sa.Column("batch_id", sa.BigInteger(), nullable=True),
        sa.Column("chamber_code", sa.String(length=30), nullable=False),
        sa.Column("chamber_temp_c", sa.Numeric(5, 2), nullable=False),
        sa.Column("relative_humidity_pct", sa.Numeric(5, 2), nullable=False),
        sa.Column("compressor_kwh", sa.Numeric(8, 2), nullable=False, server_default="12"),
        sa.Column("door_open_minutes", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("recorded_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["batch_id"], ["precooling_batches.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["facility_id"], ["packhouse_facilities.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "packhouse_dispatch_manifests",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("batch_id", sa.BigInteger(), nullable=False),
        sa.Column("facility_id", sa.BigInteger(), nullable=False),
        sa.Column("dispatched_by_id", sa.BigInteger(), nullable=False),
        sa.Column("manifest_code", sa.String(length=40), nullable=False),
        sa.Column("buyer_destination", sa.String(length=160), nullable=False),
        sa.Column("dispatched_tonnes", sa.Numeric(9, 2), nullable=False),
        sa.Column("reefer_setpoint_c", sa.Numeric(5, 2), nullable=False),
        sa.Column("fefo_rank_score", sa.Numeric(6, 2), nullable=False, server_default="100"),
        sa.Column("dispatched_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["batch_id"], ["precooling_batches.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["dispatched_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["facility_id"], ["packhouse_facilities.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("manifest_code", name="uq_packhouse_manifest_code"),
    )


def downgrade() -> None:
    op.drop_table("packhouse_dispatch_manifests")
    op.drop_table("cold_chamber_telemetry")
    op.drop_table("precooling_batches")
    op.drop_table("packhouse_facilities")
