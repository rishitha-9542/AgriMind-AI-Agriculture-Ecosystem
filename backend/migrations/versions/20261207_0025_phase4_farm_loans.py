"""Phase 4 Farm Credit Loans and EMI Repayments tables."""

import sqlalchemy as sa
from alembic import op

revision = "20261207_0025"
down_revision = "20261207_0024"
branch_labels = None
depends_on = None


def _table_kwargs():
    bind = op.get_bind()
    if bind.dialect.name == "mysql":
        return {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_unicode_ci"}
    return {}


def upgrade():
    pk_type = sa.BigInteger().with_variant(sa.Integer(), "sqlite")

    op.create_table(
        "farm_loans",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("farm_id", pk_type, nullable=False),
        sa.Column("created_by_id", pk_type, nullable=True),
        sa.Column("loan_code", sa.String(40), nullable=False),
        sa.Column("lender_name", sa.String(140), nullable=False),
        sa.Column("loan_type", sa.String(40), nullable=False, server_default="crop_kcc"),
        sa.Column("principal_amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("interest_rate_pct", sa.Numeric(5, 2), nullable=False, server_default="7.00"),
        sa.Column("tenure_months", sa.Integer(), nullable=False, server_default="12"),
        sa.Column("monthly_emi", sa.Numeric(12, 2), nullable=False),
        sa.Column("outstanding_principal", sa.Numeric(14, 2), nullable=False),
        sa.Column("disbursement_date", sa.Date(), nullable=False),
        sa.Column("maturity_date", sa.Date(), nullable=True),
        sa.Column("status", sa.String(30), nullable=False, server_default="active"),
        sa.Column("purpose", sa.String(200), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_farm_loans"),
        sa.UniqueConstraint("loan_code", name="uq_farm_loans_code"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_farm_loans_farm", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], name="fk_farm_loans_user", ondelete="SET NULL"),
        **_table_kwargs(),
    )
    op.create_index("ix_farm_loans_farm_id", "farm_loans", ["farm_id"])
    op.create_index("ix_farm_loans_loan_type", "farm_loans", ["loan_type"])
    op.create_index("ix_farm_loans_disbursement_date", "farm_loans", ["disbursement_date"])
    op.create_index("ix_farm_loans_status", "farm_loans", ["status"])

    op.create_table(
        "farm_loan_repayments",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("loan_id", pk_type, nullable=False),
        sa.Column("recorded_by_id", pk_type, nullable=True),
        sa.Column("payment_date", sa.Date(), nullable=False),
        sa.Column("amount_paid", sa.Numeric(12, 2), nullable=False),
        sa.Column("principal_component", sa.Numeric(12, 2), nullable=False),
        sa.Column("interest_component", sa.Numeric(12, 2), nullable=False),
        sa.Column("payment_method", sa.String(30), nullable=False, server_default="bank_transfer"),
        sa.Column("reference_no", sa.String(100), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_farm_loan_repayments"),
        sa.ForeignKeyConstraint(["loan_id"], ["farm_loans.id"], name="fk_loan_repayments_loan", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["recorded_by_id"], ["users.id"], name="fk_loan_repayments_user", ondelete="SET NULL"),
        **_table_kwargs(),
    )
    op.create_index("ix_farm_loan_repayments_loan_id", "farm_loan_repayments", ["loan_id"])
    op.create_index("ix_farm_loan_repayments_payment_date", "farm_loan_repayments", ["payment_date"])


def downgrade():
    op.drop_table("farm_loan_repayments")
    op.drop_table("farm_loans")
