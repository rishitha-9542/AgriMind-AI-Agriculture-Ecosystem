"""Phase 6 IoT Field Automation Triggers & Executions migration."""

import sqlalchemy as sa
from alembic import op

revision = "20261208_0030"
down_revision = "20261208_0029"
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
        "iot_automation_triggers",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("farm_id", pk_type, nullable=False),
        sa.Column("plot_id", pk_type, nullable=True),
        sa.Column("device_id", pk_type, nullable=True),
        sa.Column("irrigation_schedule_id", pk_type, nullable=True),
        sa.Column("created_by_id", pk_type, nullable=False),
        sa.Column("name", sa.String(140), nullable=False),
        sa.Column("trigger_metric", sa.String(50), nullable=False),
        sa.Column("operator", sa.String(20), nullable=False, server_default="lt"),
        sa.Column("threshold_value", sa.Numeric(10, 3), nullable=False),
        sa.Column("action_type", sa.String(40), nullable=False),
        sa.Column("water_source", sa.String(40), nullable=False, server_default="drip_tank"),
        sa.Column("action_duration_minutes", sa.Integer(), nullable=False, server_default="30"),
        sa.Column("action_volume_liters", sa.Numeric(12, 2), nullable=False, server_default="500.00"),
        sa.Column("cooldown_minutes", sa.Integer(), nullable=False, server_default="120"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("execution_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_executed_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_iot_automation_triggers"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_iot_auto_farm", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], name="fk_iot_auto_plot", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["device_id"], ["iot_devices.id"], name="fk_iot_auto_device", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["irrigation_schedule_id"],
            ["irrigation_schedules.id"],
            name="fk_iot_auto_schedule",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], name="fk_iot_auto_user", ondelete="RESTRICT"),
        **_table_kwargs(),
    )
    op.create_index("ix_iot_auto_triggers_farm_id", "iot_automation_triggers", ["farm_id"])
    op.create_index("ix_iot_auto_triggers_device_id", "iot_automation_triggers", ["device_id"])

    op.create_table(
        "iot_automation_executions",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("trigger_id", pk_type, nullable=False),
        sa.Column("farm_id", pk_type, nullable=False),
        sa.Column("plot_id", pk_type, nullable=True),
        sa.Column("device_id", pk_type, nullable=False),
        sa.Column("reading_id", pk_type, nullable=True),
        sa.Column("water_log_id", pk_type, nullable=True),
        sa.Column("action_type", sa.String(40), nullable=False),
        sa.Column("status", sa.String(30), nullable=False, server_default="executed"),
        sa.Column("observed_value", sa.Numeric(10, 3), nullable=False),
        sa.Column("water_dispatched_liters", sa.Numeric(12, 2), nullable=False, server_default="0.00"),
        sa.Column("summary", sa.String(300), nullable=False),
        sa.Column("executed_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_iot_automation_executions"),
        sa.ForeignKeyConstraint(
            ["trigger_id"], ["iot_automation_triggers.id"], name="fk_iot_exec_trigger", ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_iot_exec_farm", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], name="fk_iot_exec_plot", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["device_id"], ["iot_devices.id"], name="fk_iot_exec_device", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["reading_id"], ["iot_sensor_readings.id"], name="fk_iot_exec_reading", ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["water_log_id"], ["water_consumption_logs.id"], name="fk_iot_exec_water_log", ondelete="SET NULL"
        ),
        **_table_kwargs(),
    )
    op.create_index("ix_iot_auto_exec_trigger_id", "iot_automation_executions", ["trigger_id"])
    op.create_index("ix_iot_auto_exec_farm_id", "iot_automation_executions", ["farm_id"])


def downgrade():
    op.drop_index("ix_iot_auto_exec_farm_id", table_name="iot_automation_executions")
    op.drop_index("ix_iot_auto_exec_trigger_id", table_name="iot_automation_executions")
    op.drop_table("iot_automation_executions")

    op.drop_index("ix_iot_auto_triggers_device_id", table_name="iot_automation_triggers")
    op.drop_index("ix_iot_auto_triggers_farm_id", table_name="iot_automation_triggers")
    op.drop_table("iot_automation_triggers")
