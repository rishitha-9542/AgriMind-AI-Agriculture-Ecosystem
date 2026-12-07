"""Phase 3 PR 5: water_consumption_logs and water_budgets tables.

Revision ID: 20261207_0006
Revises: 20261207_0005
Create Date: 20261207 21:00:00

"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_0006"
down_revision = "20261207_0005"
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
        "water_consumption_logs",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("farm_id", BIGINT_PK, nullable=False),
        sa.Column("plot_id", BIGINT_PK, nullable=False),
        sa.Column("schedule_id", BIGINT_PK, nullable=True),
        sa.Column("logged_by_id", BIGINT_PK, nullable=True),
        sa.Column("log_code", sa.String(length=50), nullable=False),
        sa.Column("irrigated_date", sa.Date(), nullable=False),
        sa.Column("water_source", sa.String(length=40), nullable=False, server_default="borewell"),
        sa.Column("irrigation_method", sa.String(length=40), nullable=False, server_default="Drip"),
        sa.Column("volume_liters", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("duration_minutes", sa.Integer(), nullable=False, server_default="45"),
        sa.Column("flow_rate_lpm", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("moisture_before_pct", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column("moisture_after_pct", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column("pump_energy_kwh", sa.Numeric(precision=8, scale=2), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_water_logs_farm_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], name="fk_water_logs_plot_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["schedule_id"], ["irrigation_schedules.id"], name="fk_water_logs_schedule_id", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["logged_by_id"], ["users.id"], name="fk_water_logs_logged_by_id", ondelete="SET NULL"),
        sa.UniqueConstraint("log_code", name="uq_water_consumption_logs_code"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_water_consumption_logs_farm_id", "water_consumption_logs", ["farm_id"])
    op.create_index("ix_water_consumption_logs_plot_id", "water_consumption_logs", ["plot_id"])
    op.create_index("ix_water_consumption_logs_schedule_id", "water_consumption_logs", ["schedule_id"])
    op.create_index("ix_water_consumption_logs_logged_by_id", "water_consumption_logs", ["logged_by_id"])
    op.create_index("ix_water_consumption_logs_log_code", "water_consumption_logs", ["log_code"], unique=True)
    op.create_index("ix_water_consumption_logs_irrigated_date", "water_consumption_logs", ["irrigated_date"])
    op.create_index("ix_water_consumption_logs_water_source", "water_consumption_logs", ["water_source"])

    op.create_table(
        "water_budgets",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("farm_id", BIGINT_PK, nullable=False),
        sa.Column("created_by_id", BIGINT_PK, nullable=True),
        sa.Column("water_source", sa.String(length=40), nullable=False, server_default="borewell"),
        sa.Column("period_type", sa.String(length=30), nullable=False, server_default="monthly"),
        sa.Column("period_start", sa.Date(), nullable=False),
        sa.Column("period_end", sa.Date(), nullable=False),
        sa.Column("allocated_liters", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("alert_threshold_pct", sa.Integer(), nullable=False, server_default="80"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_water_budgets_farm_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], name="fk_water_budgets_created_by_id", ondelete="SET NULL"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_water_budgets_farm_id", "water_budgets", ["farm_id"])
    op.create_index("ix_water_budgets_created_by_id", "water_budgets", ["created_by_id"])
    op.create_index("ix_water_budgets_water_source", "water_budgets", ["water_source"])
    op.create_index("ix_water_budgets_period_start", "water_budgets", ["period_start"])
    op.create_index("ix_water_budgets_period_end", "water_budgets", ["period_end"])


def downgrade():
    op.drop_index("ix_water_budgets_period_end", table_name="water_budgets")
    op.drop_index("ix_water_budgets_period_start", table_name="water_budgets")
    op.drop_index("ix_water_budgets_water_source", table_name="water_budgets")
    op.drop_index("ix_water_budgets_created_by_id", table_name="water_budgets")
    op.drop_index("ix_water_budgets_farm_id", table_name="water_budgets")
    op.drop_table("water_budgets")

    op.drop_index("ix_water_consumption_logs_water_source", table_name="water_consumption_logs")
    op.drop_index("ix_water_consumption_logs_irrigated_date", table_name="water_consumption_logs")
    op.drop_index("ix_water_consumption_logs_log_code", table_name="water_consumption_logs")
    op.drop_index("ix_water_consumption_logs_logged_by_id", table_name="water_consumption_logs")
    op.drop_index("ix_water_consumption_logs_schedule_id", table_name="water_consumption_logs")
    op.drop_index("ix_water_consumption_logs_plot_id", table_name="water_consumption_logs")
    op.drop_index("ix_water_consumption_logs_farm_id", table_name="water_consumption_logs")
    op.drop_table("water_consumption_logs")
