"""Phase 10 PR #140: Custom Hiring Centers and operator dispatches.

Revision ID: 20261209_0082
Revises: 20261209_0081
Create Date: 2026-12-09
"""

from alembic import op
import sqlalchemy as sa


revision = "20261209_0082"
down_revision = "20261209_0081"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "chc_service_centers",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("managed_by_id", sa.BigInteger(), nullable=False),
        sa.Column("hub_code", sa.String(length=40), nullable=False),
        sa.Column("center_name", sa.String(length=140), nullable=False),
        sa.Column("district", sa.String(length=80), nullable=False),
        sa.Column("service_radius_km", sa.Numeric(6, 2), nullable=False, server_default="25"),
        sa.Column("drone_units", sa.Integer(), nullable=False, server_default="2"),
        sa.Column("tractor_units", sa.Integer(), nullable=False, server_default="4"),
        sa.Column("subsidy_scheme_code", sa.String(length=40), nullable=False, server_default="SMAM-CHC"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["managed_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("hub_code", name="uq_chc_hub_code"),
    )
    op.create_table(
        "chc_operator_dispatches",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("center_id", sa.BigInteger(), nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("requested_by_id", sa.BigInteger(), nullable=False),
        sa.Column("dispatch_code", sa.String(length=40), nullable=False),
        sa.Column("service_type", sa.String(length=60), nullable=False),
        sa.Column("operator_name", sa.String(length=100), nullable=False),
        sa.Column("scheduled_date", sa.Date(), nullable=False),
        sa.Column("acres_serviced", sa.Numeric(8, 2), nullable=False),
        sa.Column("rate_per_acre_inr", sa.Numeric(8, 2), nullable=False),
        sa.Column("total_fee_inr", sa.Numeric(12, 2), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="scheduled"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["center_id"], ["chc_service_centers.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["requested_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("dispatch_code", name="uq_chc_dispatch_code"),
    )


def downgrade() -> None:
    op.drop_table("chc_operator_dispatches")
    op.drop_table("chc_service_centers")
