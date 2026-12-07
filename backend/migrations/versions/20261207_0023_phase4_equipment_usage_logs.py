"""Phase 4 Equipment Usage Timesheet Logs table."""

import sqlalchemy as sa
from alembic import op

revision = "20261207_0023"
down_revision = "20261207_0022"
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
        "equipment_usage_logs",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("booking_id", pk_type, nullable=False),
        sa.Column("equipment_id", pk_type, nullable=False),
        sa.Column("logged_by_id", pk_type, nullable=True),
        sa.Column("work_date", sa.Date(), nullable=False),
        sa.Column("operator_name", sa.String(120), nullable=False),
        sa.Column("hours_operated", sa.Numeric(6, 2), nullable=False),
        sa.Column("acres_covered", sa.Numeric(8, 2), nullable=False, server_default="0.00"),
        sa.Column("fuel_consumed_liters", sa.Numeric(8, 2), nullable=False, server_default="0.00"),
        sa.Column("start_meter", sa.Numeric(10, 1), nullable=True),
        sa.Column("end_meter", sa.Numeric(10, 1), nullable=True),
        sa.Column("task_notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_equipment_usage_logs"),
        sa.ForeignKeyConstraint(["booking_id"], ["equipment_bookings.id"], name="fk_usage_logs_booking", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["equipment_id"], ["equipment_assets.id"], name="fk_usage_logs_equipment", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["logged_by_id"], ["users.id"], name="fk_usage_logs_user", ondelete="SET NULL"),
        **_table_kwargs(),
    )
    op.create_index("ix_equipment_usage_logs_booking_id", "equipment_usage_logs", ["booking_id"])
    op.create_index("ix_equipment_usage_logs_equipment_id", "equipment_usage_logs", ["equipment_id"])
    op.create_index("ix_equipment_usage_logs_work_date", "equipment_usage_logs", ["work_date"])


def downgrade():
    op.drop_table("equipment_usage_logs")
