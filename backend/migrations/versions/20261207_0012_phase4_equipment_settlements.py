"""Phase 4 PR 13: equipment_settlements table.

Revision ID: 20261207_0012
Revises: 20261207_0011
Create Date: 20261207 22:30:00

"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_0012"
down_revision = "20261207_0011"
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
        "equipment_settlements",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("booking_id", BIGINT_PK, nullable=False),
        sa.Column("equipment_id", BIGINT_PK, nullable=False),
        sa.Column("renter_id", BIGINT_PK, nullable=False),
        sa.Column("owner_id", BIGINT_PK, nullable=False),
        sa.Column("inspected_by_id", BIGINT_PK, nullable=True),
        sa.Column("invoice_number", sa.String(length=50), nullable=False),
        sa.Column("return_date", sa.Date(), nullable=False),
        sa.Column("end_meter_reading", sa.Numeric(precision=10, scale=1), nullable=True),
        sa.Column("actual_hours_used", sa.Numeric(precision=8, scale=1), nullable=False, server_default="0.0"),
        sa.Column("base_rental_charge", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("overtime_charge", sa.Numeric(precision=12, scale=2), nullable=False, server_default="0.00"),
        sa.Column("damage_fee", sa.Numeric(precision=12, scale=2), nullable=False, server_default="0.00"),
        sa.Column("deposit_collected", sa.Numeric(precision=10, scale=2), nullable=False, server_default="0.00"),
        sa.Column("deposit_refunded", sa.Numeric(precision=10, scale=2), nullable=False, server_default="0.00"),
        sa.Column("net_payable_amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("amount_paid", sa.Numeric(precision=12, scale=2), nullable=False, server_default="0.00"),
        sa.Column("payment_method", sa.String(length=30), nullable=False, server_default="upi"),
        sa.Column("payment_reference", sa.String(length=100), nullable=True),
        sa.Column("settlement_status", sa.String(length=30), nullable=False, server_default="settled"),
        sa.Column("return_condition", sa.String(length=30), nullable=False, server_default="good"),
        sa.Column("inspection_notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["booking_id"], ["equipment_bookings.id"], name="fk_eqp_set_booking_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["equipment_id"], ["equipment_assets.id"], name="fk_eqp_set_asset_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["renter_id"], ["users.id"], name="fk_eqp_set_renter_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"], name="fk_eqp_set_owner_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["inspected_by_id"], ["users.id"], name="fk_eqp_set_inspector_id", ondelete="SET NULL"),
        sa.UniqueConstraint("booking_id", name="uq_equipment_settlements_booking_id"),
        sa.UniqueConstraint("invoice_number", name="uq_equipment_settlements_invoice"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_equipment_settlements_booking_id", "equipment_settlements", ["booking_id"], unique=True)
    op.create_index("ix_equipment_settlements_equipment_id", "equipment_settlements", ["equipment_id"])
    op.create_index("ix_equipment_settlements_renter_id", "equipment_settlements", ["renter_id"])
    op.create_index("ix_equipment_settlements_owner_id", "equipment_settlements", ["owner_id"])
    op.create_index("ix_equipment_settlements_inspected_by_id", "equipment_settlements", ["inspected_by_id"])
    op.create_index("ix_equipment_settlements_invoice_number", "equipment_settlements", ["invoice_number"], unique=True)
    op.create_index("ix_equipment_settlements_return_date", "equipment_settlements", ["return_date"])
    op.create_index("ix_equipment_settlements_settlement_status", "equipment_settlements", ["settlement_status"])


def downgrade():
    op.drop_index("ix_equipment_settlements_settlement_status", table_name="equipment_settlements")
    op.drop_index("ix_equipment_settlements_return_date", table_name="equipment_settlements")
    op.drop_index("ix_equipment_settlements_invoice_number", table_name="equipment_settlements")
    op.drop_index("ix_equipment_settlements_inspected_by_id", table_name="equipment_settlements")
    op.drop_index("ix_equipment_settlements_owner_id", table_name="equipment_settlements")
    op.drop_index("ix_equipment_settlements_renter_id", table_name="equipment_settlements")
    op.drop_index("ix_equipment_settlements_equipment_id", table_name="equipment_settlements")
    op.drop_index("ix_equipment_settlements_booking_id", table_name="equipment_settlements")
    op.drop_table("equipment_settlements")
