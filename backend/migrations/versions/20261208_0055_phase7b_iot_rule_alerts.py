"""Phase 7B PR #68: IoT rule alert incident log table.

Revision ID: 20261208_0055
Revises: 20261208_0054
Create Date: 2026-12-08
"""

from alembic import op
import sqlalchemy as sa


revision = "20261208_0055"
down_revision = "20261208_0054"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "iot_rule_alert_events",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("rule_id", sa.BigInteger(), nullable=False),
        sa.Column("device_id", sa.BigInteger(), nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("reading_id", sa.BigInteger(), nullable=True),
        sa.Column("acknowledged_by_id", sa.BigInteger(), nullable=True),
        sa.Column("metric_key", sa.String(length=50), nullable=False),
        sa.Column("observed_value", sa.Numeric(precision=10, scale=3), nullable=False),
        sa.Column("severity", sa.String(length=20), nullable=False, server_default="warning"),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="open"),
        sa.Column("message", sa.String(length=300), nullable=False),
        sa.Column("triggered_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["rule_id"], ["iot_alert_rules.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["device_id"], ["iot_devices.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["reading_id"], ["iot_sensor_readings.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["acknowledged_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_iot_rule_alert_events_rule_id", "iot_rule_alert_events", ["rule_id"])
    op.create_index("ix_iot_rule_alert_events_device_id", "iot_rule_alert_events", ["device_id"])
    op.create_index("ix_iot_rule_alert_events_farm_id", "iot_rule_alert_events", ["farm_id"])
    op.create_index("ix_iot_rule_alert_events_status", "iot_rule_alert_events", ["status"])
    op.create_index("ix_iot_rule_alert_events_triggered_at", "iot_rule_alert_events", ["triggered_at"])


def downgrade() -> None:
    op.drop_index("ix_iot_rule_alert_events_triggered_at", table_name="iot_rule_alert_events")
    op.drop_index("ix_iot_rule_alert_events_status", table_name="iot_rule_alert_events")
    op.drop_index("ix_iot_rule_alert_events_farm_id", table_name="iot_rule_alert_events")
    op.drop_index("ix_iot_rule_alert_events_device_id", table_name="iot_rule_alert_events")
    op.drop_index("ix_iot_rule_alert_events_rule_id", table_name="iot_rule_alert_events")
    op.drop_table("iot_rule_alert_events")
