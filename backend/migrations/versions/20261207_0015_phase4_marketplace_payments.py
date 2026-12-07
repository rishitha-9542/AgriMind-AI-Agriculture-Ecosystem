"""Phase 4 PR 16: marketplace_payments table.

Revision ID: 20261207_0015
Revises: 20261207_0014
Create Date: 20261207 23:15:00

"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_0015"
down_revision = "20261207_0014"
branch_labels = None
depends_on = None

BIGINT_PK = sa.BigInteger().with_variant(sa.Integer(), "sqlite")
MYSQL_OPTS = {
    "mysql_engine": "InnoDB",
    "mysql_charset": "utf8mb4",
    "mysql_collate": "utf8mb4_unicode_ci",
}


def upgrade():
    op.create_table(
        "marketplace_payments",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("order_id", BIGINT_PK, nullable=False),
        sa.Column("buyer_id", BIGINT_PK, nullable=False),
        sa.Column("seller_id", BIGINT_PK, nullable=False),
        sa.Column("recorded_by_id", BIGINT_PK, nullable=True),
        sa.Column("transaction_code", sa.String(length=50), nullable=False),
        sa.Column("invoice_number", sa.String(length=50), nullable=False),
        sa.Column("payment_method", sa.String(length=30), nullable=False, server_default="upi"),
        sa.Column("payment_reference", sa.String(length=100), nullable=True),
        sa.Column("gross_amount", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("platform_fee", sa.Numeric(precision=12, scale=2), nullable=False, server_default="0.00"),
        sa.Column("net_seller_payout", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("payment_status", sa.String(length=30), nullable=False, server_default="paid"),
        sa.Column("paid_at", sa.DateTime(), nullable=False),
        sa.Column("settled_at", sa.DateTime(), nullable=True),
        sa.Column("payout_reference", sa.String(length=100), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["order_id"], ["marketplace_orders.id"], name="fk_mkt_pay_order_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["buyer_id"], ["users.id"], name="fk_mkt_pay_buyer_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["seller_id"], ["users.id"], name="fk_mkt_pay_seller_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["recorded_by_id"], ["users.id"], name="fk_mkt_pay_recorder_id", ondelete="SET NULL"),
        sa.UniqueConstraint("order_id", name="uq_marketplace_payments_order_id"),
        sa.UniqueConstraint("transaction_code", name="uq_marketplace_payments_tx_code"),
        sa.UniqueConstraint("invoice_number", name="uq_marketplace_payments_invoice"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_marketplace_payments_order_id", "marketplace_payments", ["order_id"], unique=True)
    op.create_index("ix_marketplace_payments_buyer_id", "marketplace_payments", ["buyer_id"])
    op.create_index("ix_marketplace_payments_seller_id", "marketplace_payments", ["seller_id"])
    op.create_index("ix_marketplace_payments_recorded_by_id", "marketplace_payments", ["recorded_by_id"])
    op.create_index("ix_marketplace_payments_transaction_code", "marketplace_payments", ["transaction_code"], unique=True)
    op.create_index("ix_marketplace_payments_invoice_number", "marketplace_payments", ["invoice_number"], unique=True)
    op.create_index("ix_marketplace_payments_payment_status", "marketplace_payments", ["payment_status"])


def downgrade():
    op.drop_index("ix_marketplace_payments_payment_status", table_name="marketplace_payments")
    op.drop_index("ix_marketplace_payments_invoice_number", table_name="marketplace_payments")
    op.drop_index("ix_marketplace_payments_transaction_code", table_name="marketplace_payments")
    op.drop_index("ix_marketplace_payments_recorded_by_id", table_name="marketplace_payments")
    op.drop_index("ix_marketplace_payments_seller_id", table_name="marketplace_payments")
    op.drop_index("ix_marketplace_payments_buyer_id", table_name="marketplace_payments")
    op.drop_index("ix_marketplace_payments_order_id", table_name="marketplace_payments")
    op.drop_table("marketplace_payments")
