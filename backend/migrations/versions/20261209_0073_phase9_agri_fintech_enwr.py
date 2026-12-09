"""Phase 9 PR #116: Electronic Warehouse Receipts (e-NWR), pledge loans, and input credit lines.

Revision ID: 20261209_0073
Revises: 20261209_0072
Create Date: 2026-12-09
"""

from alembic import op
import sqlalchemy as sa


revision = "20261209_0073"
down_revision = "20261209_0072"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "electronic_warehouse_receipts",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("issued_to_id", sa.BigInteger(), nullable=False),
        sa.Column("enwr_number", sa.String(length=50), nullable=False),
        sa.Column("commodity", sa.String(length=80), nullable=False),
        sa.Column("quality_grade", sa.String(length=40), nullable=False, server_default="Grade A"),
        sa.Column("quantity_quintals", sa.Numeric(10, 2), nullable=False),
        sa.Column("benchmark_price_inr_qtl", sa.Numeric(10, 2), nullable=False),
        sa.Column("market_valuation_inr", sa.Numeric(14, 2), nullable=False),
        sa.Column("warehouse_name", sa.String(length=140), nullable=False),
        sa.Column("pledge_status", sa.String(length=30), nullable=False, server_default="unencumbered"),
        sa.Column("expiry_date", sa.Date(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["issued_to_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("enwr_number", name="uq_enwr_number"),
    )
    op.create_table(
        "pledge_loan_drawdowns",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("enwr_id", sa.BigInteger(), nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("borrower_id", sa.BigInteger(), nullable=False),
        sa.Column("loan_account_no", sa.String(length=50), nullable=False),
        sa.Column("lender_name", sa.String(length=120), nullable=False),
        sa.Column("principal_inr", sa.Numeric(14, 2), nullable=False),
        sa.Column("outstanding_inr", sa.Numeric(14, 2), nullable=False),
        sa.Column("interest_rate_pct", sa.Numeric(5, 2), nullable=False, server_default="7"),
        sa.Column("current_ltv_pct", sa.Numeric(5, 2), nullable=False),
        sa.Column("margin_call_triggered", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["borrower_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["enwr_id"], ["electronic_warehouse_receipts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("loan_account_no", name="uq_pledge_loan_acct"),
    )
    op.create_table(
        "crop_input_credit_lines",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("borrower_id", sa.BigInteger(), nullable=False),
        sa.Column("credit_code", sa.String(length=40), nullable=False),
        sa.Column("sanctioned_limit_inr", sa.Numeric(14, 2), nullable=False),
        sa.Column("utilized_inr", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("season_label", sa.String(length=40), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["borrower_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("credit_code", name="uq_input_credit_code"),
    )


def downgrade() -> None:
    op.drop_table("crop_input_credit_lines")
    op.drop_table("pledge_loan_drawdowns")
    op.drop_table("electronic_warehouse_receipts")
