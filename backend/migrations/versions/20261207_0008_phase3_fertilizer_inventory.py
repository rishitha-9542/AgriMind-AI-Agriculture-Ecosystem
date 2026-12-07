"""Phase 3 PR 8: fertilizer_inventory_items and fertilizer_transactions tables.

Revision ID: 20261207_0008
Revises: 20261207_0007
Create Date: 20261207 21:30:00

"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_0008"
down_revision = "20261207_0007"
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
        "fertilizer_inventory_items",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("farm_id", BIGINT_PK, nullable=False),
        sa.Column("created_by_id", BIGINT_PK, nullable=True),
        sa.Column("sku_code", sa.String(length=50), nullable=False),
        sa.Column("product_name", sa.String(length=120), nullable=False),
        sa.Column("category", sa.String(length=40), nullable=False, server_default="npk_complex"),
        sa.Column("npk_ratio", sa.String(length=30), nullable=True),
        sa.Column("manufacturer", sa.String(length=100), nullable=True),
        sa.Column("batch_number", sa.String(length=60), nullable=False),
        sa.Column("quantity_on_hand", sa.Numeric(precision=12, scale=2), nullable=False, server_default="0.00"),
        sa.Column("unit", sa.String(length=20), nullable=False, server_default="kg"),
        sa.Column("reorder_level", sa.Numeric(precision=12, scale=2), nullable=False, server_default="20.00"),
        sa.Column("unit_cost", sa.Numeric(precision=10, scale=2), nullable=False, server_default="0.00"),
        sa.Column("hazard_level", sa.String(length=30), nullable=False, server_default="caution"),
        sa.Column("storage_requirements", sa.String(length=200), nullable=True),
        sa.Column("expiry_date", sa.Date(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_fert_items_farm_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], name="fk_fert_items_created_by_id", ondelete="SET NULL"),
        sa.UniqueConstraint("sku_code", name="uq_fertilizer_inventory_items_sku"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_fertilizer_inventory_items_farm_id", "fertilizer_inventory_items", ["farm_id"])
    op.create_index("ix_fertilizer_inventory_items_created_by_id", "fertilizer_inventory_items", ["created_by_id"])
    op.create_index("ix_fertilizer_inventory_items_sku_code", "fertilizer_inventory_items", ["sku_code"], unique=True)
    op.create_index("ix_fertilizer_inventory_items_product_name", "fertilizer_inventory_items", ["product_name"])
    op.create_index("ix_fertilizer_inventory_items_category", "fertilizer_inventory_items", ["category"])
    op.create_index("ix_fertilizer_inventory_items_hazard_level", "fertilizer_inventory_items", ["hazard_level"])
    op.create_index("ix_fertilizer_inventory_items_expiry_date", "fertilizer_inventory_items", ["expiry_date"])

    op.create_table(
        "fertilizer_transactions",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("fertilizer_item_id", BIGINT_PK, nullable=False),
        sa.Column("farm_id", BIGINT_PK, nullable=False),
        sa.Column("plot_id", BIGINT_PK, nullable=True),
        sa.Column("performed_by_id", BIGINT_PK, nullable=True),
        sa.Column("transaction_type", sa.String(length=30), nullable=False),
        sa.Column("quantity_delta", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("balance_after", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("transaction_date", sa.Date(), nullable=False),
        sa.Column("application_rate_kg_ha", sa.Numeric(precision=8, scale=2), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["fertilizer_item_id"], ["fertilizer_inventory_items.id"], name="fk_fert_tx_item_id", ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_fert_tx_farm_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], name="fk_fert_tx_plot_id", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["performed_by_id"], ["users.id"], name="fk_fert_tx_user_id", ondelete="SET NULL"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_fertilizer_transactions_fertilizer_item_id", "fertilizer_transactions", ["fertilizer_item_id"])
    op.create_index("ix_fertilizer_transactions_farm_id", "fertilizer_transactions", ["farm_id"])
    op.create_index("ix_fertilizer_transactions_plot_id", "fertilizer_transactions", ["plot_id"])
    op.create_index("ix_fertilizer_transactions_performed_by_id", "fertilizer_transactions", ["performed_by_id"])
    op.create_index("ix_fertilizer_transactions_transaction_type", "fertilizer_transactions", ["transaction_type"])
    op.create_index("ix_fertilizer_transactions_transaction_date", "fertilizer_transactions", ["transaction_date"])


def downgrade():
    op.drop_index("ix_fertilizer_transactions_transaction_date", table_name="fertilizer_transactions")
    op.drop_index("ix_fertilizer_transactions_transaction_type", table_name="fertilizer_transactions")
    op.drop_index("ix_fertilizer_transactions_performed_by_id", table_name="fertilizer_transactions")
    op.drop_index("ix_fertilizer_transactions_plot_id", table_name="fertilizer_transactions")
    op.drop_index("ix_fertilizer_transactions_farm_id", table_name="fertilizer_transactions")
    op.drop_index("ix_fertilizer_transactions_fertilizer_item_id", table_name="fertilizer_transactions")
    op.drop_table("fertilizer_transactions")

    op.drop_index("ix_fertilizer_inventory_items_expiry_date", table_name="fertilizer_inventory_items")
    op.drop_index("ix_fertilizer_inventory_items_hazard_level", table_name="fertilizer_inventory_items")
    op.drop_index("ix_fertilizer_inventory_items_category", table_name="fertilizer_inventory_items")
    op.drop_index("ix_fertilizer_inventory_items_product_name", table_name="fertilizer_inventory_items")
    op.drop_index("ix_fertilizer_inventory_items_sku_code", table_name="fertilizer_inventory_items")
    op.drop_index("ix_fertilizer_inventory_items_created_by_id", table_name="fertilizer_inventory_items")
    op.drop_index("ix_fertilizer_inventory_items_farm_id", table_name="fertilizer_inventory_items")
    op.drop_table("fertilizer_inventory_items")
