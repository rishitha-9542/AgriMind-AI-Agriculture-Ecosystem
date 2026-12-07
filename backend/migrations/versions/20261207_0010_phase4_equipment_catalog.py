"""Phase 4 PR 11: equipment_assets and equipment_maintenance_logs tables.

Revision ID: 20261207_0010
Revises: 20261207_0009
Create Date: 20261207 22:00:00

"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_0010"
down_revision = "20261207_0009"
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
        "equipment_assets",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("owner_id", BIGINT_PK, nullable=False),
        sa.Column("farm_id", BIGINT_PK, nullable=True),
        sa.Column("asset_code", sa.String(length=50), nullable=False),
        sa.Column("name", sa.String(length=140), nullable=False),
        sa.Column("category", sa.String(length=40), nullable=False, server_default="tractor"),
        sa.Column("brand", sa.String(length=80), nullable=True),
        sa.Column("model_number", sa.String(length=80), nullable=True),
        sa.Column("manufacturing_year", sa.Integer(), nullable=True),
        sa.Column("horsepower", sa.Numeric(precision=6, scale=1), nullable=True),
        sa.Column("fuel_type", sa.String(length=40), nullable=True),
        sa.Column("serial_number", sa.String(length=80), nullable=True),
        sa.Column("hourly_rate", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("daily_rate", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("security_deposit", sa.Numeric(precision=10, scale=2), nullable=False, server_default="0.00"),
        sa.Column("condition", sa.String(length=30), nullable=False, server_default="good"),
        sa.Column("availability_status", sa.String(length=30), nullable=False, server_default="available"),
        sa.Column("location_district", sa.String(length=80), nullable=True),
        sa.Column("location_state", sa.String(length=80), nullable=True),
        sa.Column("hour_meter_reading", sa.Numeric(precision=10, scale=1), nullable=False, server_default="0.0"),
        sa.Column("last_service_date", sa.Date(), nullable=True),
        sa.Column("next_service_due_hours", sa.Numeric(precision=10, scale=1), nullable=True),
        sa.Column("operator_included", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"], name="fk_equipment_owner_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_equipment_farm_id", ondelete="SET NULL"),
        sa.UniqueConstraint("asset_code", name="uq_equipment_assets_code"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_equipment_assets_owner_id", "equipment_assets", ["owner_id"])
    op.create_index("ix_equipment_assets_farm_id", "equipment_assets", ["farm_id"])
    op.create_index("ix_equipment_assets_asset_code", "equipment_assets", ["asset_code"], unique=True)
    op.create_index("ix_equipment_assets_name", "equipment_assets", ["name"])
    op.create_index("ix_equipment_assets_category", "equipment_assets", ["category"])
    op.create_index("ix_equipment_assets_availability_status", "equipment_assets", ["availability_status"])
    op.create_index("ix_equipment_assets_location_district", "equipment_assets", ["location_district"])

    op.create_table(
        "equipment_maintenance_logs",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("equipment_id", BIGINT_PK, nullable=False),
        sa.Column("logged_by_id", BIGINT_PK, nullable=True),
        sa.Column("service_date", sa.Date(), nullable=False),
        sa.Column("service_type", sa.String(length=60), nullable=False),
        sa.Column("cost_amount", sa.Numeric(precision=10, scale=2), nullable=False, server_default="0.00"),
        sa.Column("meter_reading_at_service", sa.Numeric(precision=10, scale=1), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["equipment_id"], ["equipment_assets.id"], name="fk_equip_maint_asset_id", ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["logged_by_id"], ["users.id"], name="fk_equip_maint_user_id", ondelete="SET NULL"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_equipment_maintenance_logs_equipment_id", "equipment_maintenance_logs", ["equipment_id"])
    op.create_index("ix_equipment_maintenance_logs_logged_by_id", "equipment_maintenance_logs", ["logged_by_id"])
    op.create_index("ix_equipment_maintenance_logs_service_date", "equipment_maintenance_logs", ["service_date"])


def downgrade():
    op.drop_index("ix_equipment_maintenance_logs_service_date", table_name="equipment_maintenance_logs")
    op.drop_index("ix_equipment_maintenance_logs_logged_by_id", table_name="equipment_maintenance_logs")
    op.drop_index("ix_equipment_maintenance_logs_equipment_id", table_name="equipment_maintenance_logs")
    op.drop_table("equipment_maintenance_logs")

    op.drop_index("ix_equipment_assets_location_district", table_name="equipment_assets")
    op.drop_index("ix_equipment_assets_availability_status", table_name="equipment_assets")
    op.drop_index("ix_equipment_assets_category", table_name="equipment_assets")
    op.drop_index("ix_equipment_assets_name", table_name="equipment_assets")
    op.drop_index("ix_equipment_assets_asset_code", table_name="equipment_assets")
    op.drop_index("ix_equipment_assets_farm_id", table_name="equipment_assets")
    op.drop_index("ix_equipment_assets_owner_id", table_name="equipment_assets")
    op.drop_table("equipment_assets")
