"""Phase 10 PR #138: Farm fixed assets and depreciation entries.

Revision ID: 20261209_0080
Revises: 20261209_0079
Create Date: 2026-12-09
"""

from alembic import op
import sqlalchemy as sa


revision = "20261209_0080"
down_revision = "20261209_0079"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "farm_fixed_assets",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("created_by_id", sa.BigInteger(), nullable=False),
        sa.Column("asset_tag", sa.String(length=40), nullable=False),
        sa.Column("asset_name", sa.String(length=140), nullable=False),
        sa.Column("asset_class", sa.String(length=50), nullable=False),
        sa.Column("purchase_date", sa.Date(), nullable=False),
        sa.Column("capex_cost_inr", sa.Numeric(14, 2), nullable=False),
        sa.Column("salvage_value_inr", sa.Numeric(14, 2), nullable=False),
        sa.Column("useful_life_years", sa.Integer(), nullable=False),
        sa.Column("depreciation_method", sa.String(length=20), nullable=False, server_default="WDV"),
        sa.Column("current_book_value_inr", sa.Numeric(14, 2), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("asset_tag", name="uq_farm_asset_tag"),
    )
    op.create_table(
        "asset_depreciation_entries",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("asset_id", sa.BigInteger(), nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("fiscal_year", sa.String(length=20), nullable=False),
        sa.Column("opening_wdv_inr", sa.Numeric(14, 2), nullable=False),
        sa.Column("depreciation_charge_inr", sa.Numeric(14, 2), nullable=False),
        sa.Column("closing_wdv_inr", sa.Numeric(14, 2), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["asset_id"], ["farm_fixed_assets.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("asset_depreciation_entries")
    op.drop_table("farm_fixed_assets")
