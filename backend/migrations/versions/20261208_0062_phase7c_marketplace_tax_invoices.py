"""Phase 7C PR #78: Marketplace HSN/GST tax invoice table.

Revision ID: 20261208_0062
Revises: 20261208_0061
Create Date: 2026-12-08
"""

from alembic import op
import sqlalchemy as sa


revision = "20261208_0062"
down_revision = "20261208_0061"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "marketplace_tax_invoices",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("order_id", sa.BigInteger(), nullable=False),
        sa.Column("buyer_id", sa.BigInteger(), nullable=False),
        sa.Column("seller_id", sa.BigInteger(), nullable=False),
        sa.Column("issued_by_id", sa.BigInteger(), nullable=False),
        sa.Column("invoice_number", sa.String(length=50), nullable=False),
        sa.Column("hsn_code", sa.String(length=20), nullable=False),
        sa.Column("seller_gstin", sa.String(length=20), nullable=True),
        sa.Column("buyer_gstin", sa.String(length=20), nullable=True),
        sa.Column("supply_type", sa.String(length=20), nullable=False, server_default="intra_state"),
        sa.Column("taxable_amount", sa.Float(), nullable=False),
        sa.Column("gst_rate_pct", sa.Float(), nullable=False, server_default="5.0"),
        sa.Column("cgst_amount", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("sgst_amount", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("igst_amount", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("total_tax_amount", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("grand_total_amount", sa.Float(), nullable=False),
        sa.Column("line_items_json", sa.JSON(), nullable=False),
        sa.Column("issued_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["buyer_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["issued_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["order_id"], ["marketplace_orders.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["seller_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("invoice_number", name="uq_marketplace_tax_invoice_number"),
        sa.UniqueConstraint("order_id", name="uq_marketplace_tax_invoice_order_id"),
    )
    op.create_index("ix_marketplace_tax_invoices_buyer_id", "marketplace_tax_invoices", ["buyer_id"])
    op.create_index("ix_marketplace_tax_invoices_issued_at", "marketplace_tax_invoices", ["issued_at"])
    op.create_index("ix_marketplace_tax_invoices_seller_id", "marketplace_tax_invoices", ["seller_id"])


def downgrade() -> None:
    op.drop_index("ix_marketplace_tax_invoices_seller_id", table_name="marketplace_tax_invoices")
    op.drop_index("ix_marketplace_tax_invoices_issued_at", table_name="marketplace_tax_invoices")
    op.drop_index("ix_marketplace_tax_invoices_buyer_id", table_name="marketplace_tax_invoices")
    op.drop_table("marketplace_tax_invoices")
