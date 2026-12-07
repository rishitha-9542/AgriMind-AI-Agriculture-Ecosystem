"""Phase 3 PR 7: seed_inventory_items and seed_transactions tables.

Revision ID: 20261207_0007
Revises: 20261207_0006
Create Date: 20261207 21:15:00

"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_0007"
down_revision = "20261207_0006"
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
        "seed_inventory_items",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("farm_id", BIGINT_PK, nullable=False),
        sa.Column("created_by_id", BIGINT_PK, nullable=True),
        sa.Column("sku_code", sa.String(length=50), nullable=False),
        sa.Column("crop_name", sa.String(length=80), nullable=False),
        sa.Column("variety_name", sa.String(length=100), nullable=False),
        sa.Column("batch_number", sa.String(length=60), nullable=False),
        sa.Column("quantity_on_hand", sa.Numeric(precision=12, scale=2), nullable=False, server_default="0.00"),
        sa.Column("unit", sa.String(length=20), nullable=False, server_default="kg"),
        sa.Column("reorder_level", sa.Numeric(precision=12, scale=2), nullable=False, server_default="10.00"),
        sa.Column("unit_cost", sa.Numeric(precision=10, scale=2), nullable=False, server_default="0.00"),
        sa.Column("germination_rate_pct", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column("is_treated", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("treatment_chemical", sa.String(length=120), nullable=True),
        sa.Column("expiry_date", sa.Date(), nullable=True),
        sa.Column("storage_location", sa.String(length=120), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_seed_items_farm_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], name="fk_seed_items_created_by_id", ondelete="SET NULL"),
        sa.UniqueConstraint("sku_code", name="uq_seed_inventory_items_sku_code"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_seed_inventory_items_farm_id", "seed_inventory_items", ["farm_id"])
    op.create_index("ix_seed_inventory_items_created_by_id", "seed_inventory_items", ["created_by_id"])
    op.create_index("ix_seed_inventory_items_sku_code", "seed_inventory_items", ["sku_code"], unique=True)
    op.create_index("ix_seed_inventory_items_crop_name", "seed_inventory_items", ["crop_name"])
    op.create_index("ix_seed_inventory_items_expiry_date", "seed_inventory_items", ["expiry_date"])

    op.create_table(
        "seed_transactions",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("seed_item_id", BIGINT_PK, nullable=False),
        sa.Column("farm_id", BIGINT_PK, nullable=False),
        sa.Column("plot_id", BIGINT_PK, nullable=True),
        sa.Column("performed_by_id", BIGINT_PK, nullable=True),
        sa.Column("transaction_type", sa.String(length=30), nullable=False),
        sa.Column("quantity_delta", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("balance_after", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("transaction_date", sa.Date(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["seed_item_id"], ["seed_inventory_items.id"], name="fk_seed_tx_item_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_seed_tx_farm_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], name="fk_seed_tx_plot_id", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["performed_by_id"], ["users.id"], name="fk_seed_tx_user_id", ondelete="SET NULL"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_seed_transactions_seed_item_id", "seed_transactions", ["seed_item_id"])
    op.create_index("ix_seed_transactions_farm_id", "seed_transactions", ["farm_id"])
    op.create_index("ix_seed_transactions_plot_id", "seed_transactions", ["plot_id"])
    op.create_index("ix_seed_transactions_performed_by_id", "seed_transactions", ["performed_by_id"])
    op.create_index("ix_seed_transactions_transaction_type", "seed_transactions", ["transaction_type"])
    op.create_index("ix_seed_transactions_transaction_date", "seed_transactions", ["transaction_date"])


def downgrade():
    op.drop_index("ix_seed_transactions_transaction_date", table_name="seed_transactions")
    op.drop_index("ix_seed_transactions_transaction_type", table_name="seed_transactions")
    op.drop_index("ix_seed_transactions_performed_by_id", table_name="seed_transactions")
    op.drop_index("ix_seed_transactions_plot_id", table_name="seed_transactions")
    op.drop_index("ix_seed_transactions_farm_id", table_name="seed_transactions")
    op.drop_index("ix_seed_transactions_seed_item_id", table_name="seed_transactions")
    op.drop_table("seed_transactions")

    op.drop_index("ix_seed_inventory_items_expiry_date", table_name="seed_inventory_items")
    op.drop_index("ix_seed_inventory_items_crop_name", table_name="seed_inventory_items")
    op.drop_index("ix_seed_inventory_items_sku_code", table_name="seed_inventory_items")
    op.drop_index("ix_seed_inventory_items_created_by_id", table_name="seed_inventory_items")
    op.drop_index("ix_seed_inventory_items_farm_id", table_name="seed_inventory_items")
    op.drop_table("seed_inventory_items")
