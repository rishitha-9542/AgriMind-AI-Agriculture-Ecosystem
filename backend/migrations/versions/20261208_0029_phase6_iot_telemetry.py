"""Phase 6 IoT Device Registry, Sensor Readings, and Threshold Alert Rules migration."""

import sqlalchemy as sa
from alembic import op

revision = "20261208_0029"
down_revision = "20261207_0028"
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
        "iot_devices",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("farm_id", pk_type, nullable=False),
        sa.Column("plot_id", pk_type, nullable=True),
        sa.Column("registered_by_id", pk_type, nullable=False),
        sa.Column("device_uid", sa.String(64), nullable=False),
        sa.Column("name", sa.String(140), nullable=False),
        sa.Column("device_type", sa.String(40), nullable=False),
        sa.Column("manufacturer", sa.String(100), nullable=True),
        sa.Column("firmware_version", sa.String(40), nullable=False, server_default="1.0.0"),
        sa.Column("api_key_hash", sa.String(128), nullable=False),
        sa.Column("api_key_prefix", sa.String(16), nullable=False),
        sa.Column("sampling_interval_sec", sa.Integer(), nullable=False, server_default="900"),
        sa.Column("calibration_offset", sa.Numeric(8, 3), nullable=False, server_default="0"),
        sa.Column("battery_pct", sa.Numeric(5, 2), nullable=True),
        sa.Column("signal_dbm", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(30), nullable=False, server_default="online"),
        sa.Column("last_seen_at", sa.DateTime(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_iot_devices"),
        sa.UniqueConstraint("device_uid", name="uq_iot_devices_uid"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_iot_devices_farm", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], name="fk_iot_devices_plot", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(
            ["registered_by_id"], ["users.id"], name="fk_iot_devices_user", ondelete="RESTRICT"
        ),
        **_table_kwargs(),
    )
    op.create_index("ix_iot_devices_farm_id", "iot_devices", ["farm_id"])
    op.create_index("ix_iot_devices_plot_id", "iot_devices", ["plot_id"])
    op.create_index("ix_iot_devices_device_type", "iot_devices", ["device_type"])
    op.create_index("ix_iot_devices_api_key_hash", "iot_devices", ["api_key_hash"])
    op.create_index("ix_iot_devices_status", "iot_devices", ["status"])

    op.create_table(
        "iot_sensor_readings",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("device_id", pk_type, nullable=False),
        sa.Column("farm_id", pk_type, nullable=False),
        sa.Column("plot_id", pk_type, nullable=True),
        sa.Column("recorded_at", sa.DateTime(), nullable=False),
        sa.Column("soil_moisture_pct", sa.Numeric(6, 2), nullable=True),
        sa.Column("soil_temp_c", sa.Numeric(6, 2), nullable=True),
        sa.Column("soil_ec_ds_m", sa.Numeric(6, 3), nullable=True),
        sa.Column("soil_ph", sa.Numeric(4, 2), nullable=True),
        sa.Column("air_temp_c", sa.Numeric(6, 2), nullable=True),
        sa.Column("humidity_pct", sa.Numeric(6, 2), nullable=True),
        sa.Column("rainfall_mm", sa.Numeric(7, 2), nullable=True),
        sa.Column("water_flow_lpm", sa.Numeric(8, 2), nullable=True),
        sa.Column("battery_pct", sa.Numeric(5, 2), nullable=True),
        sa.Column("rssi_dbm", sa.Integer(), nullable=True),
        sa.Column("is_anomaly", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("anomaly_reason", sa.String(300), nullable=True),
        sa.Column("raw_payload_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_iot_sensor_readings"),
        sa.ForeignKeyConstraint(["device_id"], ["iot_devices.id"], name="fk_iot_readings_device", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_iot_readings_farm", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], name="fk_iot_readings_plot", ondelete="SET NULL"),
        **_table_kwargs(),
    )
    op.create_index("ix_iot_readings_device_recorded", "iot_sensor_readings", ["device_id", "recorded_at"])
    op.create_index("ix_iot_sensor_readings_farm_id", "iot_sensor_readings", ["farm_id"])
    op.create_index("ix_iot_sensor_readings_is_anomaly", "iot_sensor_readings", ["is_anomaly"])

    op.create_table(
        "iot_alert_rules",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("farm_id", pk_type, nullable=False),
        sa.Column("plot_id", pk_type, nullable=True),
        sa.Column("device_id", pk_type, nullable=True),
        sa.Column("created_by_id", pk_type, nullable=False),
        sa.Column("name", sa.String(140), nullable=False),
        sa.Column("metric_key", sa.String(50), nullable=False),
        sa.Column("operator", sa.String(30), nullable=False),
        sa.Column("threshold_min", sa.Numeric(10, 3), nullable=True),
        sa.Column("threshold_max", sa.Numeric(10, 3), nullable=True),
        sa.Column("severity", sa.String(20), nullable=False, server_default="warning"),
        sa.Column("cooldown_minutes", sa.Integer(), nullable=False, server_default="60"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("last_triggered_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_iot_alert_rules"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_iot_rules_farm", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], name="fk_iot_rules_plot", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["device_id"], ["iot_devices.id"], name="fk_iot_rules_device", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], name="fk_iot_rules_user", ondelete="RESTRICT"),
        **_table_kwargs(),
    )
    op.create_index("ix_iot_alert_rules_farm_id", "iot_alert_rules", ["farm_id"])
    op.create_index("ix_iot_alert_rules_metric_key", "iot_alert_rules", ["metric_key"])


def downgrade():
    op.drop_index("ix_iot_alert_rules_metric_key", table_name="iot_alert_rules")
    op.drop_index("ix_iot_alert_rules_farm_id", table_name="iot_alert_rules")
    op.drop_table("iot_alert_rules")

    op.drop_index("ix_iot_sensor_readings_is_anomaly", table_name="iot_sensor_readings")
    op.drop_index("ix_iot_sensor_readings_farm_id", table_name="iot_sensor_readings")
    op.drop_index("ix_iot_readings_device_recorded", table_name="iot_sensor_readings")
    op.drop_table("iot_sensor_readings")

    op.drop_index("ix_iot_devices_status", table_name="iot_devices")
    op.drop_index("ix_iot_devices_api_key_hash", table_name="iot_devices")
    op.drop_index("ix_iot_devices_device_type", table_name="iot_devices")
    op.drop_index("ix_iot_devices_plot_id", table_name="iot_devices")
    op.drop_index("ix_iot_devices_farm_id", table_name="iot_devices")
    op.drop_table("iot_devices")
