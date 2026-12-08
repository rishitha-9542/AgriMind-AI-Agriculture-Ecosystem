"""Phase 6 Warehouse Storage Lots & Traceability Events migration."""

import sqlalchemy as sa
from alembic import op

revision = "20261208_0039"
down_revision = "20261208_0038"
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
        "warehouse_storage_lots",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("farm_id", pk_type, nullable=False),
        sa.Column("plot_id", pk_type, nullable=True),
        sa.Column("listing_id", pk_type, nullable=True),
        sa.Column("created_by_id", pk_type, nullable=False),
        sa.Column("batch_code", sa.String(50), nullable=False),
        sa.Column("warehouse_name", sa.String(140), nullable=False),
        sa.Column("crop_name", sa.String(100), nullable=False),
        sa.Column("variety", sa.String(100), nullable=True),
        sa.Column("storage_mode", sa.String(40), nullable=False, server_default="cold_room"),
        sa.Column("quantity_kg", sa.Numeric(12, 2), nullable=False),
        sa.Column("remaining_kg", sa.Numeric(12, 2), nullable=False),
        sa.Column("target_temp_c", sa.Numeric(5, 2), nullable=False, server_default="4.00"),
        sa.Column("current_temp_c", sa.Numeric(5, 2), nullable=False, server_default="4.00"),
        sa.Column("humidity_pct", sa.Numeric(5, 2), nullable=False, server_default="65.00"),
        sa.Column("moisture_pct", sa.Numeric(5, 2), nullable=True),
        sa.Column("spoilage_risk_pct", sa.Numeric(5, 2), nullable=False, server_default="2.00"),
        sa.Column("stored_at", sa.Date(), nullable=False),
        sa.Column("best_before_date", sa.Date(), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="stored"),
        sa.Column("passport_hash", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_warehouse_storage_lots"),
        sa.UniqueConstraint("batch_code", name="uq_warehouse_batch_code"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_wh_lot_farm", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], name="fk_wh_lot_plot", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(
            ["listing_id"], ["marketplace_listings.id"], name="fk_wh_lot_listing", ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], name="fk_wh_lot_user", ondelete="RESTRICT"),
        **_table_kwargs(),
    )
    op.create_index("ix_warehouse_lots_farm_id", "warehouse_storage_lots", ["farm_id"])
    op.create_index("ix_warehouse_lots_status", "warehouse_storage_lots", ["status"])

    op.create_table(
        "traceability_events",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("lot_id", pk_type, nullable=False),
        sa.Column("actor_id", pk_type, nullable=False),
        sa.Column("event_stage", sa.String(40), nullable=False),
        sa.Column("location_name", sa.String(140), nullable=False),
        sa.Column("temperature_c", sa.Numeric(5, 2), nullable=True),
        sa.Column("notes", sa.String(300), nullable=True),
        sa.Column("previous_hash", sa.String(64), nullable=False),
        sa.Column("event_hash", sa.String(64), nullable=False),
        sa.Column("recorded_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_traceability_events"),
        sa.ForeignKeyConstraint(
            ["lot_id"], ["warehouse_storage_lots.id"], name="fk_trace_evt_lot", ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["actor_id"], ["users.id"], name="fk_trace_evt_actor", ondelete="RESTRICT"),
        **_table_kwargs(),
    )
    op.create_index("ix_traceability_events_lot_id", "traceability_events", ["lot_id"])
    op.create_index("ix_traceability_events_hash", "traceability_events", ["event_hash"])


def downgrade():
    op.drop_index("ix_traceability_events_hash", table_name="traceability_events")
    op.drop_index("ix_traceability_events_lot_id", table_name="traceability_events")
    op.drop_table("traceability_events")

    op.drop_index("ix_warehouse_lots_status", table_name="warehouse_storage_lots")
    op.drop_index("ix_warehouse_lots_farm_id", table_name="warehouse_storage_lots")
    op.drop_table("warehouse_storage_lots")
