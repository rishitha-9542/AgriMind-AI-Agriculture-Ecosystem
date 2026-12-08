"""Phase 7C PR #77: FPO cooperative pool pro-rata payout settlement ledger.

Revision ID: 20261208_0061
Revises: 20261208_0060
Create Date: 2026-12-08
"""

from alembic import op
import sqlalchemy as sa


revision = "20261208_0061"
down_revision = "20261208_0060"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "cooperative_pool_settlements",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("pool_id", sa.BigInteger(), nullable=False),
        sa.Column("settled_by_id", sa.BigInteger(), nullable=False),
        sa.Column("settlement_code", sa.String(length=40), nullable=False),
        sa.Column("buyer_name", sa.String(length=160), nullable=False),
        sa.Column("final_price_per_kg", sa.Float(), nullable=False),
        sa.Column("total_quantity_kg", sa.Float(), nullable=False),
        sa.Column("gross_proceeds", sa.Float(), nullable=False),
        sa.Column("commission_pct", sa.Float(), nullable=False, server_default="2.5"),
        sa.Column("commission_amount", sa.Float(), nullable=False),
        sa.Column("net_distributable_amount", sa.Float(), nullable=False),
        sa.Column("member_payouts_json", sa.JSON(), nullable=False),
        sa.Column("settled_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["pool_id"], ["cooperative_pool_offers.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["settled_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("settlement_code", name="uq_coop_pool_settlement_code"),
    )
    op.create_index("ix_cooperative_pool_settlements_pool_id", "cooperative_pool_settlements", ["pool_id"])
    op.create_index("ix_cooperative_pool_settlements_settled_at", "cooperative_pool_settlements", ["settled_at"])


def downgrade() -> None:
    op.drop_index("ix_cooperative_pool_settlements_settled_at", table_name="cooperative_pool_settlements")
    op.drop_index("ix_cooperative_pool_settlements_pool_id", table_name="cooperative_pool_settlements")
    op.drop_table("cooperative_pool_settlements")
