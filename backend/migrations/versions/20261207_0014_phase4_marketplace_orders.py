"""Phase 4 PR 15: marketplace_orders and marketplace_order_items tables.

Revision ID: 20261207_0014
Revises: 20261207_0013
Create Date: 20261207 23:00:00

"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_0014"
down_revision = "20261207_0013"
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
        "marketplace_orders",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("buyer_id", BIGINT_PK, nullable=False),
        sa.Column("seller_id", BIGINT_PK, nullable=False),
        sa.Column("order_number", sa.String(length=50), nullable=False),
        sa.Column("order_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="placed"),
        sa.Column("subtotal_amount", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("delivery_fee", sa.Numeric(precision=10, scale=2), nullable=False, server_default="0.00"),
        sa.Column("total_amount", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("delivery_address", sa.Text(), nullable=True),
        sa.Column("buyer_notes", sa.Text(), nullable=True),
        sa.Column("confirmed_at", sa.DateTime(), nullable=True),
        sa.Column("delivered_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["buyer_id"], ["users.id"], name="fk_mkt_ord_buyer_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["seller_id"], ["users.id"], name="fk_mkt_ord_seller_id", ondelete="CASCADE"),
        sa.UniqueConstraint("order_number", name="uq_marketplace_orders_number"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_marketplace_orders_buyer_id", "marketplace_orders", ["buyer_id"])
    op.create_index("ix_marketplace_orders_seller_id", "marketplace_orders", ["seller_id"])
    op.create_index("ix_marketplace_orders_order_number", "marketplace_orders", ["order_number"], unique=True)
    op.create_index("ix_marketplace_orders_order_date", "marketplace_orders", ["order_date"])
    op.create_index("ix_marketplace_orders_status", "marketplace_orders", ["status"])

    op.create_table(
        "marketplace_order_items",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("order_id", BIGINT_PK, nullable=False),
        sa.Column("listing_id", BIGINT_PK, nullable=True),
        sa.Column("crop_name", sa.String(length=80), nullable=False),
        sa.Column("title", sa.String(length=150), nullable=False),
        sa.Column("quantity", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("unit", sa.String(length=20), nullable=False, server_default="kg"),
        sa.Column("unit_price", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("line_total", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["order_id"], ["marketplace_orders.id"], name="fk_mkt_ord_item_order_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["listing_id"], ["marketplace_listings.id"], name="fk_mkt_ord_item_listing_id", ondelete="SET NULL"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_marketplace_order_items_order_id", "marketplace_order_items", ["order_id"])
    op.create_index("ix_marketplace_order_items_listing_id", "marketplace_order_items", ["listing_id"])


def downgrade():
    op.drop_index("ix_marketplace_order_items_listing_id", table_name="marketplace_order_items")
    op.drop_index("ix_marketplace_order_items_order_id", table_name="marketplace_order_items")
    op.drop_table("marketplace_order_items")

    op.drop_index("ix_marketplace_orders_status", table_name="marketplace_orders")
    op.drop_index("ix_marketplace_orders_order_date", table_name="marketplace_orders")
    op.drop_index("ix_marketplace_orders_order_number", table_name="marketplace_orders")
    op.drop_index("ix_marketplace_orders_seller_id", table_name="marketplace_orders")
    op.drop_index("ix_marketplace_orders_buyer_id", table_name="marketplace_orders")
    op.drop_table("marketplace_orders")
