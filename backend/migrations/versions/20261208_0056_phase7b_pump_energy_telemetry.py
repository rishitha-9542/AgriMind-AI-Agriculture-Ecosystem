"""Phase 7B PR #70: Water pump energy & cavitation telemetry table.

Revision ID: 20261208_0056
Revises: 20261208_0055
Create Date: 2026-12-08
"""

from alembic import op
import sqlalchemy as sa


revision = "20261208_0056"
down_revision = "20261208_0055"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "pump_energy_telemetry",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("plot_id", sa.BigInteger(), nullable=True),
        sa.Column("device_id", sa.BigInteger(), nullable=True),
        sa.Column("recorded_by_id", sa.BigInteger(), nullable=True),
        sa.Column("pump_name", sa.String(length=100), nullable=False),
        sa.Column("energy_source", sa.String(length=30), nullable=False, server_default="solar"),
        sa.Column("runtime_minutes", sa.Integer(), nullable=False),
        sa.Column("power_kw", sa.Numeric(precision=6, scale=2), nullable=False),
        sa.Column("energy_kwh", sa.Numeric(precision=10, scale=3), nullable=False),
        sa.Column("water_pumped_liters", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("specific_energy_kwh_per_1000l", sa.Numeric(precision=8, scale=3), nullable=False),
        sa.Column("cavitation_alert", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("energy_cost_inr", sa.Numeric(precision=10, scale=2), nullable=False, server_default="0.00"),
        sa.Column("recorded_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["device_id"], ["iot_devices.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["recorded_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_pump_energy_telemetry_farm_id", "pump_energy_telemetry", ["farm_id"])
    op.create_index("ix_pump_energy_telemetry_energy_source", "pump_energy_telemetry", ["energy_source"])
    op.create_index("ix_pump_energy_telemetry_cavitation_alert", "pump_energy_telemetry", ["cavitation_alert"])
    op.create_index("ix_pump_energy_telemetry_recorded_at", "pump_energy_telemetry", ["recorded_at"])


def downgrade() -> None:
    op.drop_index("ix_pump_energy_telemetry_recorded_at", table_name="pump_energy_telemetry")
    op.drop_index("ix_pump_energy_telemetry_cavitation_alert", table_name="pump_energy_telemetry")
    op.drop_index("ix_pump_energy_telemetry_energy_source", table_name="pump_energy_telemetry")
    op.drop_index("ix_pump_energy_telemetry_farm_id", table_name="pump_energy_telemetry")
    op.drop_table("pump_energy_telemetry")
