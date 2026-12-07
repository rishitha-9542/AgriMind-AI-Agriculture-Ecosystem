"""Phase 4 PR 12: equipment_bookings table.

Revision ID: 20261207_0011
Revises: 20261207_0010
Create Date: 20261207 22:15:00

"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_0011"
down_revision = "20261207_0010"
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
        "equipment_bookings",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("equipment_id", BIGINT_PK, nullable=False),
        sa.Column("renter_id", BIGINT_PK, nullable=False),
        sa.Column("owner_id", BIGINT_PK, nullable=False),
        sa.Column("farm_id", BIGINT_PK, nullable=True),
        sa.Column("plot_id", BIGINT_PK, nullable=True),
        sa.Column("approved_by_id", BIGINT_PK, nullable=True),
        sa.Column("booking_code", sa.String(length=50), nullable=False),
        sa.Column("rate_type", sa.String(length=20), nullable=False, server_default="daily"),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("planned_hours", sa.Numeric(precision=8, scale=1), nullable=True),
        sa.Column("estimated_rental_amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("security_deposit_required", sa.Numeric(precision=10, scale=2), nullable=False, server_default="0.00"),
        sa.Column("operator_requested", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="requested"),
        sa.Column("start_meter_reading", sa.Numeric(precision=10, scale=1), nullable=True),
        sa.Column("purpose_notes", sa.Text(), nullable=True),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["equipment_id"], ["equipment_assets.id"], name="fk_eqp_bkg_asset_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["renter_id"], ["users.id"], name="fk_eqp_bkg_renter_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"], name="fk_eqp_bkg_owner_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_eqp_bkg_farm_id", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], name="fk_eqp_bkg_plot_id", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["approved_by_id"], ["users.id"], name="fk_eqp_bkg_approver_id", ondelete="SET NULL"),
        sa.UniqueConstraint("booking_code", name="uq_equipment_bookings_code"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_equipment_bookings_equipment_id", "equipment_bookings", ["equipment_id"])
    op.create_index("ix_equipment_bookings_renter_id", "equipment_bookings", ["renter_id"])
    op.create_index("ix_equipment_bookings_owner_id", "equipment_bookings", ["owner_id"])
    op.create_index("ix_equipment_bookings_farm_id", "equipment_bookings", ["farm_id"])
    op.create_index("ix_equipment_bookings_plot_id", "equipment_bookings", ["plot_id"])
    op.create_index("ix_equipment_bookings_approved_by_id", "equipment_bookings", ["approved_by_id"])
    op.create_index("ix_equipment_bookings_booking_code", "equipment_bookings", ["booking_code"], unique=True)
    op.create_index("ix_equipment_bookings_start_date", "equipment_bookings", ["start_date"])
    op.create_index("ix_equipment_bookings_end_date", "equipment_bookings", ["end_date"])
    op.create_index("ix_equipment_bookings_status", "equipment_bookings", ["status"])


def downgrade():
    op.drop_index("ix_equipment_bookings_status", table_name="equipment_bookings")
    op.drop_index("ix_equipment_bookings_end_date", table_name="equipment_bookings")
    op.drop_index("ix_equipment_bookings_start_date", table_name="equipment_bookings")
    op.drop_index("ix_equipment_bookings_booking_code", table_name="equipment_bookings")
    op.drop_index("ix_equipment_bookings_approved_by_id", table_name="equipment_bookings")
    op.drop_index("ix_equipment_bookings_plot_id", table_name="equipment_bookings")
    op.drop_index("ix_equipment_bookings_farm_id", table_name="equipment_bookings")
    op.drop_index("ix_equipment_bookings_owner_id", table_name="equipment_bookings")
    op.drop_index("ix_equipment_bookings_renter_id", table_name="equipment_bookings")
    op.drop_index("ix_equipment_bookings_equipment_id", table_name="equipment_bookings")
    op.drop_table("equipment_bookings")
