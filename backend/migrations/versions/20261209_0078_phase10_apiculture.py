"""Phase 10 PR #135: Apiculture colonies, pollination contracts & honey harvest lots.

Revision ID: 20261209_0078
Revises: 20261209_0077
Create Date: 2026-12-09
"""

from alembic import op
import sqlalchemy as sa


revision = "20261209_0078"
down_revision = "20261209_0077"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "apiary_colonies",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("managed_by_id", sa.BigInteger(), nullable=False),
        sa.Column("colony_code", sa.String(length=40), nullable=False),
        sa.Column("species", sa.String(length=60), nullable=False, server_default="Apis mellifera"),
        sa.Column("box_count", sa.Integer(), nullable=False, server_default="10"),
        sa.Column("queen_age_months", sa.Integer(), nullable=False, server_default="8"),
        sa.Column("brood_frames_avg", sa.Numeric(4, 1), nullable=False, server_default="6.5"),
        sa.Column("varroa_mite_pct", sa.Numeric(4, 2), nullable=False, server_default="1.2"),
        sa.Column("floral_forage_source", sa.String(length=100), nullable=False, server_default="Mustard & Sunflower"),
        sa.Column("health_status", sa.String(length=30), nullable=False, server_default="strong"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["managed_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("colony_code", name="uq_apiary_colony_code"),
    )
    op.create_table(
        "pollination_contracts",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("colony_id", sa.BigInteger(), nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("plot_id", sa.BigInteger(), nullable=True),
        sa.Column("contract_code", sa.String(length=40), nullable=False),
        sa.Column("target_crop", sa.String(length=60), nullable=False),
        sa.Column("hives_deployed", sa.Integer(), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("rental_fee_inr", sa.Numeric(10, 2), nullable=False),
        sa.Column("estimated_yield_boost_pct", sa.Numeric(5, 2), nullable=False, server_default="18"),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["colony_id"], ["apiary_colonies.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("contract_code", name="uq_pollination_contract_code"),
    )
    op.create_table(
        "honey_harvest_lots",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("colony_id", sa.BigInteger(), nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("harvested_by_id", sa.BigInteger(), nullable=False),
        sa.Column("lot_code", sa.String(length=40), nullable=False),
        sa.Column("harvest_date", sa.Date(), nullable=False),
        sa.Column("floral_origin", sa.String(length=80), nullable=False),
        sa.Column("quantity_kg", sa.Numeric(9, 2), nullable=False),
        sa.Column("moisture_pct", sa.Numeric(4, 2), nullable=False),
        sa.Column("hmf_mg_kg", sa.Numeric(6, 2), nullable=False, server_default="12"),
        sa.Column("nmr_authentic", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("agmark_grade", sa.String(length=30), nullable=False),
        sa.Column("valuation_inr", sa.Numeric(12, 2), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["colony_id"], ["apiary_colonies.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["harvested_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("lot_code", name="uq_honey_lot_code"),
    )


def downgrade() -> None:
    op.drop_table("honey_harvest_lots")
    op.drop_table("pollination_contracts")
    op.drop_table("apiary_colonies")
