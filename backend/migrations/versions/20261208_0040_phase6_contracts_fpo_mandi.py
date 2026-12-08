"""Phase 6 Forward Contracts, Cooperative FPO Pools & Mandi Price Benchmarks migration."""

import sqlalchemy as sa
from alembic import op

revision = "20261208_0040"
down_revision = "20261208_0039"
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
        "forward_contracts",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("buyer_id", pk_type, nullable=False),
        sa.Column("seller_id", pk_type, nullable=True),
        sa.Column("farm_id", pk_type, nullable=True),
        sa.Column("contract_code", sa.String(40), nullable=False),
        sa.Column("crop_name", sa.String(100), nullable=False),
        sa.Column("quality_grade", sa.String(40), nullable=False, server_default="Grade A"),
        sa.Column("contracted_quantity_kg", sa.Numeric(12, 2), nullable=False),
        sa.Column("fulfilled_quantity_kg", sa.Numeric(12, 2), nullable=False, server_default="0.00"),
        sa.Column("guaranteed_price_per_kg", sa.Numeric(10, 2), nullable=False),
        sa.Column("advance_deposit_amount", sa.Numeric(12, 2), nullable=False, server_default="0.00"),
        sa.Column("delivery_window_start", sa.Date(), nullable=False),
        sa.Column("delivery_window_end", sa.Date(), nullable=False),
        sa.Column("delivery_district", sa.String(100), nullable=False),
        sa.Column("status", sa.String(30), nullable=False, server_default="open"),
        sa.Column("terms_notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_forward_contracts"),
        sa.UniqueConstraint("contract_code", name="uq_forward_contract_code"),
        sa.ForeignKeyConstraint(["buyer_id"], ["users.id"], name="fk_fwd_contract_buyer", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["seller_id"], ["users.id"], name="fk_fwd_contract_seller", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_fwd_contract_farm", ondelete="SET NULL"),
        **_table_kwargs(),
    )
    op.create_index("ix_forward_contracts_crop", "forward_contracts", ["crop_name"])
    op.create_index("ix_forward_contracts_status", "forward_contracts", ["status"])

    op.create_table(
        "cooperative_pool_offers",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("coordinator_id", pk_type, nullable=False),
        sa.Column("pool_code", sa.String(40), nullable=False),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("crop_name", sa.String(100), nullable=False),
        sa.Column("district", sa.String(100), nullable=False),
        sa.Column("target_quantity_kg", sa.Numeric(12, 2), nullable=False),
        sa.Column("committed_quantity_kg", sa.Numeric(12, 2), nullable=False, server_default="0.00"),
        sa.Column("floor_price_per_kg", sa.Numeric(10, 2), nullable=False),
        sa.Column("closing_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(30), nullable=False, server_default="collecting"),
        sa.Column("members_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_cooperative_pool_offers"),
        sa.UniqueConstraint("pool_code", name="uq_coop_pool_code"),
        sa.ForeignKeyConstraint(["coordinator_id"], ["users.id"], name="fk_coop_pool_coord", ondelete="RESTRICT"),
        **_table_kwargs(),
    )
    op.create_index("ix_coop_pools_crop", "cooperative_pool_offers", ["crop_name"])

    op.create_table(
        "mandi_price_benchmarks",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("recorded_by_id", pk_type, nullable=True),
        sa.Column("market_name", sa.String(140), nullable=False),
        sa.Column("district", sa.String(100), nullable=False),
        sa.Column("state", sa.String(100), nullable=False),
        sa.Column("crop_name", sa.String(100), nullable=False),
        sa.Column("variety", sa.String(100), nullable=True),
        sa.Column("price_date", sa.Date(), nullable=False),
        sa.Column("min_price_quintal", sa.Numeric(10, 2), nullable=False),
        sa.Column("modal_price_quintal", sa.Numeric(10, 2), nullable=False),
        sa.Column("max_price_quintal", sa.Numeric(10, 2), nullable=False),
        sa.Column("arrival_tonnes", sa.Numeric(10, 2), nullable=False, server_default="10.00"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_mandi_price_benchmarks"),
        sa.ForeignKeyConstraint(["recorded_by_id"], ["users.id"], name="fk_mandi_user", ondelete="SET NULL"),
        **_table_kwargs(),
    )
    op.create_index("ix_mandi_crop_date", "mandi_price_benchmarks", ["crop_name", "price_date"])


def downgrade():
    op.drop_index("ix_mandi_crop_date", table_name="mandi_price_benchmarks")
    op.drop_table("mandi_price_benchmarks")

    op.drop_index("ix_coop_pools_crop", table_name="cooperative_pool_offers")
    op.drop_table("cooperative_pool_offers")

    op.drop_index("ix_forward_contracts_status", table_name="forward_contracts")
    op.drop_index("ix_forward_contracts_crop", table_name="forward_contracts")
    op.drop_table("forward_contracts")
