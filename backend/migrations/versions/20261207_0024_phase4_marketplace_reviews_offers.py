"""Phase 4 Marketplace Reviews and Price Negotiation Offers tables."""

import sqlalchemy as sa
from alembic import op

revision = "20261207_0024"
down_revision = "20261207_0023"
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
        "marketplace_reviews",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("listing_id", pk_type, nullable=False),
        sa.Column("reviewer_id", pk_type, nullable=False),
        sa.Column("rating", sa.Integer(), nullable=False),
        sa.Column("freshness_score", sa.Integer(), nullable=False, server_default="5"),
        sa.Column("comment", sa.Text(), nullable=False),
        sa.Column("is_verified_buyer", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_marketplace_reviews"),
        sa.ForeignKeyConstraint(["listing_id"], ["marketplace_listings.id"], name="fk_mkt_reviews_listing", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["reviewer_id"], ["users.id"], name="fk_mkt_reviews_reviewer", ondelete="CASCADE"),
        **_table_kwargs(),
    )
    op.create_index("ix_marketplace_reviews_listing_id", "marketplace_reviews", ["listing_id"])
    op.create_index("ix_marketplace_reviews_reviewer_id", "marketplace_reviews", ["reviewer_id"])

    op.create_table(
        "marketplace_price_offers",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("listing_id", pk_type, nullable=False),
        sa.Column("buyer_id", pk_type, nullable=False),
        sa.Column("seller_id", pk_type, nullable=False),
        sa.Column("offer_code", sa.String(40), nullable=False),
        sa.Column("requested_quantity", sa.Numeric(12, 2), nullable=False),
        sa.Column("offered_price_per_unit", sa.Numeric(10, 2), nullable=False),
        sa.Column("counter_price_per_unit", sa.Numeric(10, 2), nullable=True),
        sa.Column("status", sa.String(30), nullable=False, server_default="pending"),
        sa.Column("buyer_notes", sa.Text(), nullable=True),
        sa.Column("seller_response", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_marketplace_price_offers"),
        sa.UniqueConstraint("offer_code", name="uq_marketplace_price_offers_code"),
        sa.ForeignKeyConstraint(["listing_id"], ["marketplace_listings.id"], name="fk_mkt_offers_listing", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["buyer_id"], ["users.id"], name="fk_mkt_offers_buyer", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["seller_id"], ["users.id"], name="fk_mkt_offers_seller", ondelete="CASCADE"),
        **_table_kwargs(),
    )
    op.create_index("ix_marketplace_price_offers_listing_id", "marketplace_price_offers", ["listing_id"])
    op.create_index("ix_marketplace_price_offers_buyer_id", "marketplace_price_offers", ["buyer_id"])
    op.create_index("ix_marketplace_price_offers_seller_id", "marketplace_price_offers", ["seller_id"])
    op.create_index("ix_marketplace_price_offers_status", "marketplace_price_offers", ["status"])


def downgrade():
    op.drop_table("marketplace_price_offers")
    op.drop_table("marketplace_reviews")
