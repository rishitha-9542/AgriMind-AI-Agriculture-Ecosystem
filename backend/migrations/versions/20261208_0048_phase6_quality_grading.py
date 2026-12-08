"""Phase 6 post-harvest grain quality assays and processing batch runs.

Revision ID: 20261208_0048
Revises: 20261208_0047
Create Date: 2026-12-08 03:45:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20261208_0048"
down_revision = "20261208_0047"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "grain_quality_assays",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("lot_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=True),
        sa.Column("inspector_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("assay_code", sa.String(length=40), nullable=False),
        sa.Column("crop_name", sa.String(length=80), nullable=False),
        sa.Column("standard_body", sa.String(length=40), nullable=False),
        sa.Column("moisture_pct", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("foreign_matter_pct", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("broken_grains_pct", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("weevil_damage_pct", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("protein_pct", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column("aflatoxin_ppb", sa.Numeric(precision=6, scale=2), nullable=False),
        sa.Column("computed_grade", sa.String(length=40), nullable=False),
        sa.Column("quality_index_score", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("passed_certification", sa.Boolean(), nullable=False),
        sa.Column("certificate_hash", sa.String(length=64), nullable=False),
        sa.Column("notes", sa.String(length=400), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["inspector_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["lot_id"], ["warehouse_storage_lots.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("assay_code", name="uq_grain_quality_assays_code"),
    )
    op.create_index("ix_grain_quality_assays_farm_id", "grain_quality_assays", ["farm_id"])
    op.create_index("ix_grain_quality_assays_lot_id", "grain_quality_assays", ["lot_id"])
    op.create_index("ix_grain_quality_assays_inspector_id", "grain_quality_assays", ["inspector_id"])
    op.create_index("ix_grain_quality_assays_assay_code", "grain_quality_assays", ["assay_code"])
    op.create_index("ix_grain_quality_assays_crop_name", "grain_quality_assays", ["crop_name"])
    op.create_index("ix_grain_quality_assays_computed_grade", "grain_quality_assays", ["computed_grade"])
    op.create_index("ix_grain_quality_assays_passed_certification", "grain_quality_assays", ["passed_certification"])

    op.create_table(
        "processing_batch_runs",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("lot_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=True),
        sa.Column("assay_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=True),
        sa.Column("created_by_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("run_code", sa.String(length=40), nullable=False),
        sa.Column("facility_name", sa.String(length=140), nullable=False),
        sa.Column("process_type", sa.String(length=40), nullable=False),
        sa.Column("input_weight_kg", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("output_primary_kg", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("byproduct_bran_husk_kg", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("reject_loss_kg", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("recovery_yield_pct", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("processing_cost_inr", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("processed_date", sa.Date(), nullable=False),
        sa.Column("notes", sa.String(length=400), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["assay_id"], ["grain_quality_assays.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["lot_id"], ["warehouse_storage_lots.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("run_code", name="uq_processing_batch_runs_code"),
    )
    op.create_index("ix_processing_batch_runs_farm_id", "processing_batch_runs", ["farm_id"])
    op.create_index("ix_processing_batch_runs_lot_id", "processing_batch_runs", ["lot_id"])
    op.create_index("ix_processing_batch_runs_assay_id", "processing_batch_runs", ["assay_id"])
    op.create_index("ix_processing_batch_runs_created_by_id", "processing_batch_runs", ["created_by_id"])
    op.create_index("ix_processing_batch_runs_run_code", "processing_batch_runs", ["run_code"])
    op.create_index("ix_processing_batch_runs_process_type", "processing_batch_runs", ["process_type"])
    op.create_index("ix_processing_batch_runs_processed_date", "processing_batch_runs", ["processed_date"])


def downgrade():
    op.drop_index("ix_processing_batch_runs_processed_date", table_name="processing_batch_runs")
    op.drop_index("ix_processing_batch_runs_process_type", table_name="processing_batch_runs")
    op.drop_index("ix_processing_batch_runs_run_code", table_name="processing_batch_runs")
    op.drop_index("ix_processing_batch_runs_created_by_id", table_name="processing_batch_runs")
    op.drop_index("ix_processing_batch_runs_assay_id", table_name="processing_batch_runs")
    op.drop_index("ix_processing_batch_runs_lot_id", table_name="processing_batch_runs")
    op.drop_index("ix_processing_batch_runs_farm_id", table_name="processing_batch_runs")
    op.drop_table("processing_batch_runs")

    op.drop_index("ix_grain_quality_assays_passed_certification", table_name="grain_quality_assays")
    op.drop_index("ix_grain_quality_assays_computed_grade", table_name="grain_quality_assays")
    op.drop_index("ix_grain_quality_assays_crop_name", table_name="grain_quality_assays")
    op.drop_index("ix_grain_quality_assays_assay_code", table_name="grain_quality_assays")
    op.drop_index("ix_grain_quality_assays_inspector_id", table_name="grain_quality_assays")
    op.drop_index("ix_grain_quality_assays_lot_id", table_name="grain_quality_assays")
    op.drop_index("ix_grain_quality_assays_farm_id", table_name="grain_quality_assays")
    op.drop_table("grain_quality_assays")
