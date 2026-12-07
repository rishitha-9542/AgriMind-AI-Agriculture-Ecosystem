"""Phase 4 Agricultural Logistics & Delivery Tracking tables."""

import sqlalchemy as sa
from alembic import op

revision = "20261207_0022"
down_revision = "20261207_0021"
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
        "logistics_vehicles",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("owner_id", pk_type, nullable=False),
        sa.Column("vehicle_code", sa.String(40), nullable=False),
        sa.Column("registration_number", sa.String(40), nullable=False),
        sa.Column("vehicle_type", sa.String(40), nullable=False, server_default="mini_truck"),
        sa.Column("capacity_kg", sa.Numeric(10, 2), nullable=False),
        sa.Column("is_refrigerated", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("driver_name", sa.String(120), nullable=False),
        sa.Column("driver_phone", sa.String(40), nullable=True),
        sa.Column("base_district", sa.String(80), nullable=True),
        sa.Column("rate_per_km", sa.Numeric(8, 2), nullable=False, server_default="18.00"),
        sa.Column("status", sa.String(30), nullable=False, server_default="available"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_logistics_vehicles"),
        sa.UniqueConstraint("vehicle_code", name="uq_logistics_vehicles_code"),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"], name="fk_logistics_vehicles_owner", ondelete="CASCADE"),
        **_table_kwargs(),
    )
    op.create_index("ix_logistics_vehicles_owner_id", "logistics_vehicles", ["owner_id"])
    op.create_index("ix_logistics_vehicles_vehicle_type", "logistics_vehicles", ["vehicle_type"])
    op.create_index("ix_logistics_vehicles_base_district", "logistics_vehicles", ["base_district"])
    op.create_index("ix_logistics_vehicles_status", "logistics_vehicles", ["status"])

    op.create_table(
        "logistics_shipments",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("shipment_code", sa.String(40), nullable=False),
        sa.Column("created_by_id", pk_type, nullable=False),
        sa.Column("vehicle_id", pk_type, nullable=True),
        sa.Column("order_id", pk_type, nullable=True),
        sa.Column("farm_id", pk_type, nullable=True),
        sa.Column("origin_location", sa.String(180), nullable=False),
        sa.Column("destination_location", sa.String(180), nullable=False),
        sa.Column("cargo_description", sa.String(180), nullable=False),
        sa.Column("cargo_weight_kg", sa.Numeric(10, 2), nullable=False),
        sa.Column("distance_km", sa.Numeric(10, 2), nullable=False, server_default="0.00"),
        sa.Column("estimated_cost", sa.Numeric(12, 2), nullable=False, server_default="0.00"),
        sa.Column("requires_cold_chain", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("target_temp_c", sa.Numeric(5, 2), nullable=True),
        sa.Column("scheduled_pickup_at", sa.DateTime(), nullable=False),
        sa.Column("expected_delivery_at", sa.DateTime(), nullable=True),
        sa.Column("actual_pickup_at", sa.DateTime(), nullable=True),
        sa.Column("delivered_at", sa.DateTime(), nullable=True),
        sa.Column("status", sa.String(30), nullable=False, server_default="scheduled"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_logistics_shipments"),
        sa.UniqueConstraint("shipment_code", name="uq_logistics_shipments_code"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], name="fk_logistics_shipments_creator", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["vehicle_id"], ["logistics_vehicles.id"], name="fk_logistics_shipments_vehicle", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["order_id"], ["marketplace_orders.id"], name="fk_logistics_shipments_order", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_logistics_shipments_farm", ondelete="SET NULL"),
        **_table_kwargs(),
    )
    op.create_index("ix_logistics_shipments_created_by_id", "logistics_shipments", ["created_by_id"])
    op.create_index("ix_logistics_shipments_vehicle_id", "logistics_shipments", ["vehicle_id"])
    op.create_index("ix_logistics_shipments_order_id", "logistics_shipments", ["order_id"])
    op.create_index("ix_logistics_shipments_farm_id", "logistics_shipments", ["farm_id"])
    op.create_index("ix_logistics_shipments_scheduled_pickup_at", "logistics_shipments", ["scheduled_pickup_at"])
    op.create_index("ix_logistics_shipments_status", "logistics_shipments", ["status"])

    op.create_table(
        "shipment_checkpoints",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("shipment_id", pk_type, nullable=False),
        sa.Column("recorded_by_id", pk_type, nullable=True),
        sa.Column("location_name", sa.String(160), nullable=False),
        sa.Column("latitude", sa.Numeric(9, 6), nullable=True),
        sa.Column("longitude", sa.Numeric(9, 6), nullable=True),
        sa.Column("checkpoint_status", sa.String(30), nullable=False),
        sa.Column("temperature_c", sa.Numeric(5, 2), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("recorded_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_shipment_checkpoints"),
        sa.ForeignKeyConstraint(["shipment_id"], ["logistics_shipments.id"], name="fk_shipment_checkpoints_shipment", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["recorded_by_id"], ["users.id"], name="fk_shipment_checkpoints_user", ondelete="SET NULL"),
        **_table_kwargs(),
    )
    op.create_index("ix_shipment_checkpoints_shipment_id", "shipment_checkpoints", ["shipment_id"])
    op.create_index("ix_shipment_checkpoints_recorded_at", "shipment_checkpoints", ["recorded_at"])


def downgrade():
    op.drop_table("shipment_checkpoints")
    op.drop_table("logistics_shipments")
    op.drop_table("logistics_vehicles")
