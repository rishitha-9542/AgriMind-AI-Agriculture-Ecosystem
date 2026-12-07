"""Phase 4 PR 17: finance_transactions and farm_expense_budgets tables.

Revision ID: 20261207_0016
Revises: 20261207_0015
Create Date: 20261207 23:30:00

"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_0016"
down_revision = "20261207_0015"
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
        "finance_transactions",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("farm_id", BIGINT_PK, nullable=False),
        sa.Column("plot_id", BIGINT_PK, nullable=True),
        sa.Column("recorded_by_id", BIGINT_PK, nullable=True),
        sa.Column("ledger_code", sa.String(length=50), nullable=False),
        sa.Column("entry_type", sa.String(length=20), nullable=False),
        sa.Column("category", sa.String(length=40), nullable=False),
        sa.Column("crop_name", sa.String(length=80), nullable=True),
        sa.Column("season", sa.String(length=40), nullable=True),
        sa.Column("transaction_date", sa.Date(), nullable=False),
        sa.Column("amount", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("payment_method", sa.String(length=30), nullable=False, server_default="upi"),
        sa.Column("counterparty", sa.String(length=150), nullable=True),
        sa.Column("reference_no", sa.String(length=100), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_fin_tx_farm_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], name="fk_fin_tx_plot_id", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["recorded_by_id"], ["users.id"], name="fk_fin_tx_user_id", ondelete="SET NULL"),
        sa.UniqueConstraint("ledger_code", name="uq_finance_transactions_code"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_finance_transactions_farm_id", "finance_transactions", ["farm_id"])
    op.create_index("ix_finance_transactions_plot_id", "finance_transactions", ["plot_id"])
    op.create_index("ix_finance_transactions_recorded_by_id", "finance_transactions", ["recorded_by_id"])
    op.create_index("ix_finance_transactions_ledger_code", "finance_transactions", ["ledger_code"], unique=True)
    op.create_index("ix_finance_transactions_entry_type", "finance_transactions", ["entry_type"])
    op.create_index("ix_finance_transactions_category", "finance_transactions", ["category"])
    op.create_index("ix_finance_transactions_crop_name", "finance_transactions", ["crop_name"])
    op.create_index("ix_finance_transactions_season", "finance_transactions", ["season"])
    op.create_index("ix_finance_transactions_transaction_date", "finance_transactions", ["transaction_date"])

    op.create_table(
        "farm_expense_budgets",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("farm_id", BIGINT_PK, nullable=False),
        sa.Column("created_by_id", BIGINT_PK, nullable=True),
        sa.Column("season", sa.String(length=40), nullable=False),
        sa.Column("category", sa.String(length=40), nullable=False),
        sa.Column("allocated_amount", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_fin_bgt_farm_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], name="fk_fin_bgt_user_id", ondelete="SET NULL"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_farm_expense_budgets_farm_id", "farm_expense_budgets", ["farm_id"])
    op.create_index("ix_farm_expense_budgets_created_by_id", "farm_expense_budgets", ["created_by_id"])
    op.create_index("ix_farm_expense_budgets_season", "farm_expense_budgets", ["season"])
    op.create_index("ix_farm_expense_budgets_category", "farm_expense_budgets", ["category"])


def downgrade():
    op.drop_index("ix_farm_expense_budgets_category", table_name="farm_expense_budgets")
    op.drop_index("ix_farm_expense_budgets_season", table_name="farm_expense_budgets")
    op.drop_index("ix_farm_expense_budgets_created_by_id", table_name="farm_expense_budgets")
    op.drop_index("ix_farm_expense_budgets_farm_id", table_name="farm_expense_budgets")
    op.drop_table("farm_expense_budgets")

    op.drop_index("ix_finance_transactions_transaction_date", table_name="finance_transactions")
    op.drop_index("ix_finance_transactions_season", table_name="finance_transactions")
    op.drop_index("ix_finance_transactions_crop_name", table_name="finance_transactions")
    op.drop_index("ix_finance_transactions_category", table_name="finance_transactions")
    op.drop_index("ix_finance_transactions_entry_type", table_name="finance_transactions")
    op.drop_index("ix_finance_transactions_ledger_code", table_name="finance_transactions")
    op.drop_index("ix_finance_transactions_recorded_by_id", table_name="finance_transactions")
    op.drop_index("ix_finance_transactions_plot_id", table_name="finance_transactions")
    op.drop_index("ix_finance_transactions_farm_id", table_name="finance_transactions")
    op.drop_table("finance_transactions")
