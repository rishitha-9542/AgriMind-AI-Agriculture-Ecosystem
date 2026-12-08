"""Phase 6 regenerative agriculture practice logs and carbon credit batches.

Revision ID: 20261208_0046
Revises: 20261208_0045
Create Date: 2026-12-08 03:15:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20261208_0046"
down_revision = "20261208_0045"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "carbon_practice_logs",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("plot_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=True),
        sa.Column("recorded_by_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("verified_by_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=True),
        sa.Column("practice_type", sa.String(length=40), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("duration_months", sa.Integer(), nullable=False),
        sa.Column("area_acres", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("baseline_soc_pct", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column("projected_soc_delta_pct", sa.Numeric(precision=6, scale=4), nullable=False),
        sa.Column("gross_co2e_tonnes", sa.Numeric(precision=10, scale=4), nullable=False),
        sa.Column("net_verified_tonnes", sa.Numeric(precision=10, scale=4), nullable=False),
        sa.Column("estimated_value_inr", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("verification_status", sa.String(length=30), nullable=False),
        sa.Column("evidence_notes", sa.Text(), nullable=True),
        sa.Column("calculation_meta_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["recorded_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["verified_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_carbon_practice_logs_farm_id", "carbon_practice_logs", ["farm_id"])
    op.create_index("ix_carbon_practice_logs_plot_id", "carbon_practice_logs", ["plot_id"])
    op.create_index("ix_carbon_practice_logs_recorded_by_id", "carbon_practice_logs", ["recorded_by_id"])
    op.create_index("ix_carbon_practice_logs_practice_type", "carbon_practice_logs", ["practice_type"])
    op.create_index("ix_carbon_practice_logs_start_date", "carbon_practice_logs", ["start_date"])
    op.create_index("ix_carbon_practice_logs_verification_status", "carbon_practice_logs", ["verification_status"])

    op.create_table(
        "carbon_credit_batches",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("issued_by_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("serial_number", sa.String(length=60), nullable=False),
        sa.Column("registry_standard", sa.String(length=60), nullable=False),
        sa.Column("vintage_year", sa.Integer(), nullable=False),
        sa.Column("gross_tonnes", sa.Numeric(precision=10, scale=4), nullable=False),
        sa.Column("buffer_pool_tonnes", sa.Numeric(precision=10, scale=4), nullable=False),
        sa.Column("net_credits_tco2e", sa.Numeric(precision=10, scale=4), nullable=False),
        sa.Column("unit_price_inr", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("buyer_entity", sa.String(length=160), nullable=True),
        sa.Column("certificate_hash", sa.String(length=64), nullable=False),
        sa.Column("retired_at", sa.DateTime(), nullable=True),
        sa.Column("source_log_ids_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["issued_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("serial_number", name="uq_carbon_batches_serial"),
    )
    op.create_index("ix_carbon_credit_batches_farm_id", "carbon_credit_batches", ["farm_id"])
    op.create_index("ix_carbon_credit_batches_issued_by_id", "carbon_credit_batches", ["issued_by_id"])
    op.create_index("ix_carbon_credit_batches_serial_number", "carbon_credit_batches", ["serial_number"])
    op.create_index("ix_carbon_credit_batches_vintage_year", "carbon_credit_batches", ["vintage_year"])
    op.create_index("ix_carbon_credit_batches_status", "carbon_credit_batches", ["status"])


def downgrade():
    op.drop_index("ix_carbon_credit_batches_status", table_name="carbon_credit_batches")
    op.drop_index("ix_carbon_credit_batches_vintage_year", table_name="carbon_credit_batches")
    op.drop_index("ix_carbon_credit_batches_serial_number", table_name="carbon_credit_batches")
    op.drop_index("ix_carbon_credit_batches_issued_by_id", table_name="carbon_credit_batches")
    op.drop_index("ix_carbon_credit_batches_farm_id", table_name="carbon_credit_batches")
    op.drop_table("carbon_credit_batches")

    op.drop_index("ix_carbon_practice_logs_verification_status", table_name="carbon_practice_logs")
    op.drop_index("ix_carbon_practice_logs_start_date", table_name="carbon_practice_logs")
    op.drop_index("ix_carbon_practice_logs_practice_type", table_name="carbon_practice_logs")
    op.drop_index("ix_carbon_practice_logs_recorded_by_id", table_name="carbon_practice_logs")
    op.drop_index("ix_carbon_practice_logs_plot_id", table_name="carbon_practice_logs")
    op.drop_index("ix_carbon_practice_logs_farm_id", table_name="carbon_practice_logs")
    op.drop_table("carbon_practice_logs")
