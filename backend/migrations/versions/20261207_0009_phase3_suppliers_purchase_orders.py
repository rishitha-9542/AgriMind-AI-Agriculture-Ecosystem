"""Phase 3 PR 9: suppliers, purchase_orders, and purchase_order_items tables.

Revision ID: 20261207_0009
Revises: 20261207_0008
Create Date: 20261207 21:45:00

"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_0009"
down_revision = "20261207_0008"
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
        "suppliers",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("farm_id", BIGINT_PK, nullable=False),
        sa.Column("created_by_id", BIGINT_PK, nullable=True),
        sa.Column("supplier_code", sa.String(length=50), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("contact_person", sa.String(length=120), nullable=True),
        sa.Column("phone", sa.String(length=40), nullable=True),
        sa.Column("email", sa.String(length=150), nullable=True),
        sa.Column("address", sa.Text(), nullable=True),
        sa.Column("supply_categories", sa.String(length=150), nullable=True),
        sa.Column("rating", sa.Numeric(precision=3, scale=2), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_suppliers_farm_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], name="fk_suppliers_created_by_id", ondelete="SET NULL"),
        sa.UniqueConstraint("supplier_code", name="uq_suppliers_code"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_suppliers_farm_id", "suppliers", ["farm_id"])
    op.create_index("ix_suppliers_created_by_id", "suppliers", ["created_by_id"])
    op.create_index("ix_suppliers_supplier_code", "suppliers", ["supplier_code"], unique=True)

    op.create_table(
        "purchase_orders",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("farm_id", BIGINT_PK, nullable=False),
        sa.Column("supplier_id", BIGINT_PK, nullable=False),
        sa.Column("created_by_id", BIGINT_PK, nullable=True),
        sa.Column("received_by_id", BIGINT_PK, nullable=True),
        sa.Column("po_number", sa.String(length=50), nullable=False),
        sa.Column("order_date", sa.Date(), nullable=False),
        sa.Column("expected_delivery_date", sa.Date(), nullable=True),
        sa.Column("received_at", sa.DateTime(), nullable=True),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="draft"),
        sa.Column("total_amount", sa.Numeric(precision=14, scale=2), nullable=False, server_default="0.00"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_po_farm_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["supplier_id"], ["suppliers.id"], name="fk_po_supplier_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], name="fk_po_created_by_id", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["received_by_id"], ["users.id"], name="fk_po_received_by_id", ondelete="SET NULL"),
        sa.UniqueConstraint("po_number", name="uq_purchase_orders_number"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_purchase_orders_farm_id", "purchase_orders", ["farm_id"])
    op.create_index("ix_purchase_orders_supplier_id", "purchase_orders", ["supplier_id"])
    op.create_index("ix_purchase_orders_created_by_id", "purchase_orders", ["created_by_id"])
    op.create_index("ix_purchase_orders_received_by_id", "purchase_orders", ["received_by_id"])
    op.create_index("ix_purchase_orders_po_number", "purchase_orders", ["po_number"], unique=True)
    op.create_index("ix_purchase_orders_order_date", "purchase_orders", ["order_date"])
    op.create_index("ix_purchase_orders_status", "purchase_orders", ["status"])

    op.create_table(
        "purchase_order_items",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("purchase_order_id", BIGINT_PK, nullable=False),
        sa.Column("item_type", sa.String(length=30), nullable=False, server_default="seed"),
        sa.Column("seed_item_id", BIGINT_PK, nullable=True),
        sa.Column("fertilizer_item_id", BIGINT_PK, nullable=True),
        sa.Column("item_name", sa.String(length=150), nullable=False),
        sa.Column("quantity", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("unit", sa.String(length=20), nullable=False, server_default="kg"),
        sa.Column("unit_price", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("line_total", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["purchase_order_id"], ["purchase_orders.id"], name="fk_po_items_order_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["seed_item_id"], ["seed_inventory_items.id"], name="fk_po_items_seed_id", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(
            ["fertilizer_item_id"], ["fertilizer_inventory_items.id"], name="fk_po_items_fert_id", ondelete="SET NULL"
        ),
        **MYSQL_OPTS,
    )
    op.create_index("ix_purchase_order_items_purchase_order_id", "purchase_order_items", ["purchase_order_id"])
    op.create_index("ix_purchase_order_items_seed_item_id", "purchase_order_items", ["seed_item_id"])
    op.create_index("ix_purchase_order_items_fertilizer_item_id", "purchase_order_items", ["fertilizer_item_id"])


def downgrade():
    op.drop_index("ix_purchase_order_items_fertilizer_item_id", table_name="purchase_order_items")
    op.drop_index("ix_purchase_order_items_seed_item_id", table_name="purchase_order_items")
    op.drop_index("ix_purchase_order_items_purchase_order_id", table_name="purchase_order_items")
    op.drop_table("purchase_order_items")

    op.drop_index("ix_purchase_orders_status", table_name="purchase_orders")
    op.drop_index("ix_purchase_orders_order_date", table_name="purchase_orders")
    op.drop_index("ix_purchase_orders_po_number", table_name="purchase_orders")
    op.drop_index("ix_purchase_orders_received_by_id", table_name="purchase_orders")
    op.drop_index("ix_purchase_orders_created_by_id", table_name="purchase_orders")
    op.drop_index("ix_purchase_orders_supplier_id", table_name="purchase_orders")
    op.drop_index("ix_purchase_orders_farm_id", table_name="purchase_orders")
    op.drop_table("purchase_orders")

    op.drop_index("ix_suppliers_supplier_code", table_name="suppliers")
    op.drop_index("ix_suppliers_created_by_id", table_name="suppliers")
    op.drop_index("ix_suppliers_farm_id", table_name="suppliers")
    op.drop_table("suppliers")
