"""Phase 6 IoT Device Registry, Sensor Readings, and Threshold Alert Rule models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin, utcnow


class IotDevice(TimestampMixin, db.Model):
    """Registered agricultural IoT sensor node linked to a farm and optional plot."""

    __tablename__ = "iot_devices"
    __table_args__ = (
        db.UniqueConstraint("device_uid", name="uq_iot_devices_uid"),
    )

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="SET NULL"), nullable=True, index=True)
    registered_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    device_uid = db.Column(db.String(64), nullable=False, index=True)
    name = db.Column(db.String(140), nullable=False)
    device_type = db.Column(db.String(40), nullable=False, index=True)
    manufacturer = db.Column(db.String(100), nullable=True)
    firmware_version = db.Column(db.String(40), nullable=False, default="1.0.0")
    api_key_hash = db.Column(db.String(128), nullable=False, index=True)
    api_key_prefix = db.Column(db.String(16), nullable=False)
    sampling_interval_sec = db.Column(db.Integer, nullable=False, default=900)
    calibration_offset = db.Column(db.Numeric(8, 3), nullable=False, default=0)
    battery_pct = db.Column(db.Numeric(5, 2), nullable=True)
    signal_dbm = db.Column(db.Integer, nullable=True)
    status = db.Column(db.String(30), nullable=False, default="online", index=True)
    last_seen_at = db.Column(db.DateTime, nullable=True, index=True)
    notes = db.Column(db.Text, nullable=True)

    farm = db.relationship("Farm")
    plot = db.relationship("FarmPlot")
    registered_by = db.relationship("User", foreign_keys=[registered_by_id])
    readings = db.relationship(
        "IotSensorReading",
        back_populates="device",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    rules = db.relationship(
        "IotAlertRule",
        back_populates="device",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "plot_id": self.plot_id,
            "plot_name": self.plot.name if self.plot else None,
            "registered_by_id": self.registered_by_id,
            "device_uid": self.device_uid,
            "name": self.name,
            "device_type": self.device_type,
            "manufacturer": self.manufacturer,
            "firmware_version": self.firmware_version,
            "api_key_prefix": self.api_key_prefix,
            "sampling_interval_sec": self.sampling_interval_sec,
            "calibration_offset": float(self.calibration_offset or 0),
            "battery_pct": float(self.battery_pct) if self.battery_pct is not None else None,
            "signal_dbm": self.signal_dbm,
            "status": self.status,
            "last_seen_at": self.last_seen_at.isoformat() if self.last_seen_at else None,
            "notes": self.notes,
            "readings_count": self.readings.count(),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class IotSensorReading(TimestampMixin, db.Model):
    """Time-series telemetry record captured by a registered field IoT node."""

    __tablename__ = "iot_sensor_readings"
    __table_args__ = (
        db.Index("ix_iot_readings_device_recorded", "device_id", "recorded_at"),
    )

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    device_id = db.Column(BIGINT_PK, db.ForeignKey("iot_devices.id", ondelete="CASCADE"), nullable=False, index=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="SET NULL"), nullable=True, index=True)
    recorded_at = db.Column(db.DateTime, default=utcnow, nullable=False, index=True)
    soil_moisture_pct = db.Column(db.Numeric(6, 2), nullable=True)
    soil_temp_c = db.Column(db.Numeric(6, 2), nullable=True)
    soil_ec_ds_m = db.Column(db.Numeric(6, 3), nullable=True)
    soil_ph = db.Column(db.Numeric(4, 2), nullable=True)
    air_temp_c = db.Column(db.Numeric(6, 2), nullable=True)
    humidity_pct = db.Column(db.Numeric(6, 2), nullable=True)
    rainfall_mm = db.Column(db.Numeric(7, 2), nullable=True)
    water_flow_lpm = db.Column(db.Numeric(8, 2), nullable=True)
    battery_pct = db.Column(db.Numeric(5, 2), nullable=True)
    rssi_dbm = db.Column(db.Integer, nullable=True)
    is_anomaly = db.Column(db.Boolean, nullable=False, default=False, index=True)
    anomaly_reason = db.Column(db.String(300), nullable=True)
    raw_payload_json = db.Column(db.JSON, nullable=True)

    device = db.relationship("IotDevice", back_populates="readings")
    farm = db.relationship("Farm")
    plot = db.relationship("FarmPlot")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "device_id": self.device_id,
            "device_uid": self.device.device_uid if self.device else None,
            "device_name": self.device.name if self.device else None,
            "farm_id": self.farm_id,
            "plot_id": self.plot_id,
            "recorded_at": self.recorded_at.isoformat() if self.recorded_at else None,
            "soil_moisture_pct": float(self.soil_moisture_pct) if self.soil_moisture_pct is not None else None,
            "soil_temp_c": float(self.soil_temp_c) if self.soil_temp_c is not None else None,
            "soil_ec_ds_m": float(self.soil_ec_ds_m) if self.soil_ec_ds_m is not None else None,
            "soil_ph": float(self.soil_ph) if self.soil_ph is not None else None,
            "air_temp_c": float(self.air_temp_c) if self.air_temp_c is not None else None,
            "humidity_pct": float(self.humidity_pct) if self.humidity_pct is not None else None,
            "rainfall_mm": float(self.rainfall_mm) if self.rainfall_mm is not None else None,
            "water_flow_lpm": float(self.water_flow_lpm) if self.water_flow_lpm is not None else None,
            "battery_pct": float(self.battery_pct) if self.battery_pct is not None else None,
            "rssi_dbm": self.rssi_dbm,
            "is_anomaly": self.is_anomaly,
            "anomaly_reason": self.anomaly_reason,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class IotAlertRule(TimestampMixin, db.Model):
    """Configurable sensor threshold rule for automated farm alert evaluation."""

    __tablename__ = "iot_alert_rules"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="SET NULL"), nullable=True, index=True)
    device_id = db.Column(BIGINT_PK, db.ForeignKey("iot_devices.id", ondelete="CASCADE"), nullable=True, index=True)
    created_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    name = db.Column(db.String(140), nullable=False)
    metric_key = db.Column(db.String(50), nullable=False, index=True)
    operator = db.Column(db.String(30), nullable=False)
    threshold_min = db.Column(db.Numeric(10, 3), nullable=True)
    threshold_max = db.Column(db.Numeric(10, 3), nullable=True)
    severity = db.Column(db.String(20), nullable=False, default="warning")
    cooldown_minutes = db.Column(db.Integer, nullable=False, default=60)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    last_triggered_at = db.Column(db.DateTime, nullable=True)

    device = db.relationship("IotDevice", back_populates="rules")
    farm = db.relationship("Farm")
    plot = db.relationship("FarmPlot")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "plot_id": self.plot_id,
            "device_id": self.device_id,
            "device_name": self.device.name if self.device else None,
            "created_by_id": self.created_by_id,
            "name": self.name,
            "metric_key": self.metric_key,
            "operator": self.operator,
            "threshold_min": float(self.threshold_min) if self.threshold_min is not None else None,
            "threshold_max": float(self.threshold_max) if self.threshold_max is not None else None,
            "severity": self.severity,
            "cooldown_minutes": self.cooldown_minutes,
            "is_active": self.is_active,
            "last_triggered_at": self.last_triggered_at.isoformat() if self.last_triggered_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class IotDeviceCalibrationLog(TimestampMixin, db.Model):
    """Audit-tracked sensor probe calibration & reference offset record."""

    __tablename__ = "iot_device_calibration_logs"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    device_id = db.Column(BIGINT_PK, db.ForeignKey("iot_devices.id", ondelete="CASCADE"), nullable=False, index=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    calibrated_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    metric_name = db.Column(db.String(50), nullable=False, default="soil_moisture_pct")
    reference_reading = db.Column(db.Numeric(10, 3), nullable=False)
    measured_reading = db.Column(db.Numeric(10, 3), nullable=False)
    computed_offset = db.Column(db.Numeric(8, 3), nullable=False)
    previous_offset = db.Column(db.Numeric(8, 3), nullable=False, default=0)
    notes = db.Column(db.String(300), nullable=True)
    calibrated_at = db.Column(db.DateTime, default=utcnow, nullable=False, index=True)

    device = db.relationship("IotDevice", foreign_keys=[device_id])
    calibrated_by = db.relationship("User", foreign_keys=[calibrated_by_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "device_id": self.device_id,
            "device_uid": self.device.device_uid if self.device else None,
            "farm_id": self.farm_id,
            "calibrated_by_id": self.calibrated_by_id,
            "calibrated_by_name": self.calibrated_by.full_name if self.calibrated_by else None,
            "metric_name": self.metric_name,
            "reference_reading": float(self.reference_reading),
            "measured_reading": float(self.measured_reading),
            "computed_offset": float(self.computed_offset),
            "previous_offset": float(self.previous_offset),
            "notes": self.notes,
            "calibrated_at": self.calibrated_at.isoformat() if self.calibrated_at else None,
        }


class IotRuleAlertEvent(TimestampMixin, db.Model):
    """Persistent alert incident logged whenever an active IotAlertRule triggers outside cooldown."""

    __tablename__ = "iot_rule_alert_events"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    rule_id = db.Column(BIGINT_PK, db.ForeignKey("iot_alert_rules.id", ondelete="CASCADE"), nullable=False, index=True)
    device_id = db.Column(BIGINT_PK, db.ForeignKey("iot_devices.id", ondelete="CASCADE"), nullable=False, index=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    reading_id = db.Column(
        BIGINT_PK, db.ForeignKey("iot_sensor_readings.id", ondelete="SET NULL"), nullable=True, index=True
    )
    acknowledged_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    metric_key = db.Column(db.String(50), nullable=False)
    observed_value = db.Column(db.Numeric(10, 3), nullable=False)
    severity = db.Column(db.String(20), nullable=False, default="warning", index=True)
    status = db.Column(db.String(20), nullable=False, default="open", index=True)
    message = db.Column(db.String(300), nullable=False)
    triggered_at = db.Column(db.DateTime, default=utcnow, nullable=False, index=True)

    rule = db.relationship("IotAlertRule", foreign_keys=[rule_id])
    device = db.relationship("IotDevice", foreign_keys=[device_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "rule_id": self.rule_id,
            "rule_name": self.rule.name if self.rule else None,
            "device_id": self.device_id,
            "device_name": self.device.name if self.device else None,
            "farm_id": self.farm_id,
            "reading_id": self.reading_id,
            "metric_key": self.metric_key,
            "observed_value": float(self.observed_value),
            "severity": self.severity,
            "status": self.status,
            "message": self.message,
            "triggered_at": self.triggered_at.isoformat() if self.triggered_at else None,
        }


class IotEdgeGatewaySync(TimestampMixin, db.Model):
    """Idempotent store-and-forward edge LoRaWAN/MQTT gateway synchronization ledger."""

    __tablename__ = "iot_edge_gateway_syncs"
    __table_args__ = (
        db.UniqueConstraint("sync_batch_uid", name="uq_iot_gateway_sync_batch_uid"),
    )

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    synced_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    gateway_uid = db.Column(db.String(64), nullable=False, index=True)
    sync_batch_uid = db.Column(db.String(80), nullable=False, index=True)
    packets_received = db.Column(db.Integer, nullable=False, default=0)
    packets_ingested = db.Column(db.Integer, nullable=False, default=0)
    anomalies_detected = db.Column(db.Integer, nullable=False, default=0)
    avg_rssi_dbm = db.Column(db.Integer, nullable=True)
    latency_ms = db.Column(db.Integer, nullable=True)
    status = db.Column(db.String(30), nullable=False, default="completed", index=True)
    synced_at = db.Column(db.DateTime, default=utcnow, nullable=False, index=True)

    farm = db.relationship("Farm", foreign_keys=[farm_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "gateway_uid": self.gateway_uid,
            "sync_batch_uid": self.sync_batch_uid,
            "packets_received": self.packets_received,
            "packets_ingested": self.packets_ingested,
            "anomalies_detected": self.anomalies_detected,
            "avg_rssi_dbm": self.avg_rssi_dbm,
            "latency_ms": self.latency_ms,
            "status": self.status,
            "synced_at": self.synced_at.isoformat() if self.synced_at else None,
        }
