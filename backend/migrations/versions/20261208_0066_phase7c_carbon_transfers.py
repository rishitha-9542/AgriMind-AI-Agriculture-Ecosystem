"""Phase 7C PR #84: Carbon credit tranche buyer transfers table.

Revision ID: 20261208_0066
Revises: 20261208_0065
Create Date: 2026-12-08
"""

from alembic import op
import sqlalchemy as sa


revision = "20261208_0066"
down_revision = "20261208_0065"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "carbon_credit_transfers",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("batch_id", sa.BigInteger(), nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("executed_by_id", sa.BigInteger(), nullable=False),
        sa.Column("transfer_code", sa.String(length=40), nullable=False),
        sa.Column("buyer_entity", sa.String(length=160), nullable=False),
        sa.Column("tonnes_transferred", sa.Float(), nullable=False),
        sa.Column("unit_price_inr", sa.Float(), nullable=False),
        sa.Column("total_consideration_inr", sa.Float(), nullable=False),
        sa.Column("registry_certificate_hash", sa.String(length=64), nullable=False),
        sa.Column("finance_tx_id", sa.BigInteger(), nullable=True),
        sa.Column("transferred_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["batch_id"], ["carbon_credit_batches.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["executed_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["finance_tx_id"], ["finance_transactions.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("transfer_code", name="uq_carbon_transfer_code"),
    )
    op.create_index("ix_carbon_credit_transfers_batch_id", "carbon_credit_transfers", ["batch_id"])
    op.create_index("ix_carbon_credit_transfers_farm_id", "carbon_credit_transfers", ["farm_id"])
    op.create_index("ix_carbon_credit_transfers_transferred_at", "carbon_credit_transfers", ["transferred_at"])


def downgrade() -> None:
    op.drop_index("ix_carbon_credit_transfers_transferred_at", table_name="carbon_credit_transfers")
    op.drop_index("ix_carbon_credit_transfers_farm_id", table_name="carbon_credit_transfers")
    op.drop_index("ix_carbon_credit_transfers_batch_id", table_name="carbon_credit_transfers")
    op.drop_table("carbon_credit_transfers")
