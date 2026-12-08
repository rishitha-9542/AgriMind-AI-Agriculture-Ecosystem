"""Phase 7B PR #67: IoT device calibration logs table.

Revision ID: 20261208_0054
Revises: 20261208_0053
Create Date: 2026-12-08
"""

from alembic import op
import sqlalchemy as sa


revision = "20261208_0054"
down_revision = "20261208_0053"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "iot_device_calibration_logs",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("device_id", sa.BigInteger(), nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("calibrated_by_id", sa.BigInteger(), nullable=False),
        sa.Column("metric_name", sa.String(length=50), nullable=False, server_default="soil_moisture_pct"),
        sa.Column("reference_reading", sa.Numeric(precision=10, scale=3), nullable=False),
        sa.Column("measured_reading", sa.Numeric(precision=10, scale=3), nullable=False),
        sa.Column("computed_offset", sa.Numeric(precision=8, scale=3), nullable=False),
        sa.Column("previous_offset", sa.Numeric(precision=8, scale=3), nullable=False, server_default="0"),
        sa.Column("notes", sa.String(length=300), nullable=True),
        sa.Column("calibrated_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["device_id"], ["iot_devices.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["calibrated_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_iot_device_calibration_logs_device_id", "iot_device_calibration_logs", ["device_id"])
    op.create_index("ix_iot_device_calibration_logs_farm_id", "iot_device_calibration_logs", ["farm_id"])
    op.create_index("ix_iot_device_calibration_logs_calibrated_at", "iot_device_calibration_logs", ["calibrated_at"])


def downgrade() -> None:
    op.drop_index("ix_iot_device_calibration_logs_calibrated_at", table_name="iot_device_calibration_logs")
    op.drop_index("ix_iot_device_calibration_logs_farm_id", table_name="iot_device_calibration_logs")
    op.drop_index("ix_iot_device_calibration_logs_device_id", table_name="iot_device_calibration_logs")
    op.drop_table("iot_device_calibration_logs")
