"""Phase 3 PR 4: irrigation_schedules table.

Revision ID: 20261207_0005
Revises: 20261207_0004
Create Date: 20261207 20:45:00

"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_0005"
down_revision = "20261207_0004"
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
        "irrigation_schedules",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("farm_id", BIGINT_PK, nullable=False),
        sa.Column("plot_id", BIGINT_PK, nullable=False),
        sa.Column("created_by_id", BIGINT_PK, nullable=True),
        sa.Column("schedule_code", sa.String(length=50), nullable=False),
        sa.Column("title", sa.String(length=120), nullable=False),
        sa.Column("crop_name", sa.String(length=80), nullable=True),
        sa.Column("irrigation_method", sa.String(length=40), nullable=False, server_default="Drip"),
        sa.Column("frequency", sa.String(length=40), nullable=False, server_default="every_3_days"),
        sa.Column("interval_days", sa.Integer(), nullable=False, server_default="3"),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column("preferred_time", sa.String(length=20), nullable=False, server_default="06:00"),
        sa.Column("duration_minutes", sa.Integer(), nullable=False, server_default="45"),
        sa.Column("planned_liters", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="active"),
        sa.Column("next_run_date", sa.Date(), nullable=True),
        sa.Column("last_run_at", sa.DateTime(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_irrigation_schedules_farm_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], name="fk_irrigation_schedules_plot_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], name="fk_irrigation_schedules_created_by_id", ondelete="SET NULL"),
        sa.UniqueConstraint("schedule_code", name="uq_irrigation_schedules_code"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_irrigation_schedules_farm_id", "irrigation_schedules", ["farm_id"])
    op.create_index("ix_irrigation_schedules_plot_id", "irrigation_schedules", ["plot_id"])
    op.create_index("ix_irrigation_schedules_created_by_id", "irrigation_schedules", ["created_by_id"])
    op.create_index("ix_irrigation_schedules_schedule_code", "irrigation_schedules", ["schedule_code"], unique=True)
    op.create_index("ix_irrigation_schedules_status", "irrigation_schedules", ["status"])
    op.create_index("ix_irrigation_schedules_next_run_date", "irrigation_schedules", ["next_run_date"])


def downgrade():
    op.drop_index("ix_irrigation_schedules_next_run_date", table_name="irrigation_schedules")
    op.drop_index("ix_irrigation_schedules_status", table_name="irrigation_schedules")
    op.drop_index("ix_irrigation_schedules_schedule_code", table_name="irrigation_schedules")
    op.drop_index("ix_irrigation_schedules_created_by_id", table_name="irrigation_schedules")
    op.drop_index("ix_irrigation_schedules_plot_id", table_name="irrigation_schedules")
    op.drop_index("ix_irrigation_schedules_farm_id", table_name="irrigation_schedules")
    op.drop_table("irrigation_schedules")
