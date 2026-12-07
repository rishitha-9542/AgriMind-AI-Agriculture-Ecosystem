"""Phase 4 PR 14: marketplace_listings table.

Revision ID: 20261207_0013
Revises: 20261207_0012
Create Date: 20261207 22:45:00

"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_0013"
down_revision = "20261207_0012"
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
        "marketplace_listings",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("seller_id", BIGINT_PK, nullable=False),
        sa.Column("farm_id", BIGINT_PK, nullable=True),
        sa.Column("plot_id", BIGINT_PK, nullable=True),
        sa.Column("listing_code", sa.String(length=50), nullable=False),
        sa.Column("title", sa.String(length=150), nullable=False),
        sa.Column("crop_name", sa.String(length=80), nullable=False),
        sa.Column("variety_name", sa.String(length=100), nullable=True),
        sa.Column("category", sa.String(length=40), nullable=False, server_default="grains"),
        sa.Column("quality_grade", sa.String(length=40), nullable=False, server_default="Grade A"),
        sa.Column("is_organic_certified", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("moisture_pct", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column("available_quantity", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("min_order_quantity", sa.Numeric(precision=10, scale=2), nullable=False, server_default="1.00"),
        sa.Column("unit", sa.String(length=20), nullable=False, server_default="kg"),
        sa.Column("price_per_unit", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("harvest_date", sa.Date(), nullable=True),
        sa.Column("available_until", sa.Date(), nullable=True),
        sa.Column("pickup_district", sa.String(length=80), nullable=True),
        sa.Column("pickup_state", sa.String(length=80), nullable=True),
        sa.Column("delivery_available", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="active"),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["seller_id"], ["users.id"], name="fk_mkt_listing_seller_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_mkt_listing_farm_id", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], name="fk_mkt_listing_plot_id", ondelete="SET NULL"),
        sa.UniqueConstraint("listing_code", name="uq_marketplace_listings_code"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_marketplace_listings_seller_id", "marketplace_listings", ["seller_id"])
    op.create_index("ix_marketplace_listings_farm_id", "marketplace_listings", ["farm_id"])
    op.create_index("ix_marketplace_listings_plot_id", "marketplace_listings", ["plot_id"])
    op.create_index("ix_marketplace_listings_listing_code", "marketplace_listings", ["listing_code"], unique=True)
    op.create_index("ix_marketplace_listings_crop_name", "marketplace_listings", ["crop_name"])
    op.create_index("ix_marketplace_listings_category", "marketplace_listings", ["category"])
    op.create_index("ix_marketplace_listings_is_organic_certified", "marketplace_listings", ["is_organic_certified"])
    op.create_index("ix_marketplace_listings_available_until", "marketplace_listings", ["available_until"])
    op.create_index("ix_marketplace_listings_pickup_district", "marketplace_listings", ["pickup_district"])
    op.create_index("ix_marketplace_listings_status", "marketplace_listings", ["status"])


def downgrade():
    op.drop_index("ix_marketplace_listings_status", table_name="marketplace_listings")
    op.drop_index("ix_marketplace_listings_pickup_district", table_name="marketplace_listings")
    op.drop_index("ix_marketplace_listings_available_until", table_name="marketplace_listings")
    op.drop_index("ix_marketplace_listings_is_organic_certified", table_name="marketplace_listings")
    op.drop_index("ix_marketplace_listings_category", table_name="marketplace_listings")
    op.drop_index("ix_marketplace_listings_crop_name", table_name="marketplace_listings")
    op.drop_index("ix_marketplace_listings_listing_code", table_name="marketplace_listings")
    op.drop_index("ix_marketplace_listings_plot_id", table_name="marketplace_listings")
    op.drop_index("ix_marketplace_listings_farm_id", table_name="marketplace_listings")
    op.drop_index("ix_marketplace_listings_seller_id", table_name="marketplace_listings")
    op.drop_table("marketplace_listings")
