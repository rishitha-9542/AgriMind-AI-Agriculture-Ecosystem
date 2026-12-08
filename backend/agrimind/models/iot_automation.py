"""Phase 6 IoT Field Automation Trigger and Execution ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin, utcnow


class IotAutomationTrigger(TimestampMixin, db.Model):
    """Automated field action rule triggered when live IoT telemetry meets a condition."""

    __tablename__ = "iot_automation_triggers"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="SET NULL"), nullable=True, index=True)
    device_id = db.Column(BIGINT_PK, db.ForeignKey("iot_devices.id", ondelete="CASCADE"), nullable=True, index=True)
    irrigation_schedule_id = db.Column(
        BIGINT_PK, db.ForeignKey("irrigation_schedules.id", ondelete="SET NULL"), nullable=True, index=True
    )
    created_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )

    name = db.Column(db.String(140), nullable=False)
    trigger_metric = db.Column(db.String(50), nullable=False, index=True)
    operator = db.Column(db.String(20), nullable=False, default="lt")
    threshold_value = db.Column(db.Numeric(10, 3), nullable=False)
    action_type = db.Column(db.String(40), nullable=False, index=True)
    water_source = db.Column(db.String(40), nullable=False, default="drip_tank")
    action_duration_minutes = db.Column(db.Integer, nullable=False, default=30)
    action_volume_liters = db.Column(db.Numeric(12, 2), nullable=False, default=500.0)
    cooldown_minutes = db.Column(db.Integer, nullable=False, default=120)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    execution_count = db.Column(db.Integer, nullable=False, default=0)
    last_executed_at = db.Column(db.DateTime, nullable=True)

    farm = db.relationship("Farm")
    plot = db.relationship("FarmPlot")
    device = db.relationship("IotDevice")
    irrigation_schedule = db.relationship("IrrigationSchedule")
    executions = db.relationship(
        "IotAutomationExecution",
        back_populates="trigger",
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
            "device_id": self.device_id,
            "device_name": self.device.name if self.device else None,
            "irrigation_schedule_id": self.irrigation_schedule_id,
            "name": self.name,
            "trigger_metric": self.trigger_metric,
            "operator": self.operator,
            "threshold_value": float(self.threshold_value),
            "action_type": self.action_type,
            "water_source": self.water_source,
            "action_duration_minutes": self.action_duration_minutes,
            "action_volume_liters": float(self.action_volume_liters),
            "cooldown_minutes": self.cooldown_minutes,
            "is_active": self.is_active,
            "execution_count": self.execution_count,
            "last_executed_at": self.last_executed_at.isoformat() if self.last_executed_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class IotAutomationExecution(TimestampMixin, db.Model):
    """Execution audit entry whenever an IoT automation trigger fires or runs a dry-run."""

    __tablename__ = "iot_automation_executions"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    trigger_id = db.Column(
        BIGINT_PK, db.ForeignKey("iot_automation_triggers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="SET NULL"), nullable=True, index=True)
    device_id = db.Column(BIGINT_PK, db.ForeignKey("iot_devices.id", ondelete="CASCADE"), nullable=False, index=True)
    reading_id = db.Column(
        BIGINT_PK, db.ForeignKey("iot_sensor_readings.id", ondelete="SET NULL"), nullable=True, index=True
    )
    water_log_id = db.Column(
        BIGINT_PK, db.ForeignKey("water_consumption_logs.id", ondelete="SET NULL"), nullable=True, index=True
    )
    action_type = db.Column(db.String(40), nullable=False)
    status = db.Column(db.String(30), nullable=False, default="executed", index=True)
    observed_value = db.Column(db.Numeric(10, 3), nullable=False)
    water_dispatched_liters = db.Column(db.Numeric(12, 2), nullable=False, default=0.0)
    summary = db.Column(db.String(300), nullable=False)
    executed_at = db.Column(db.DateTime, default=utcnow, nullable=False, index=True)

    trigger = db.relationship("IotAutomationTrigger", back_populates="executions")
    device = db.relationship("IotDevice")
    plot = db.relationship("FarmPlot")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "trigger_id": self.trigger_id,
            "trigger_name": self.trigger.name if self.trigger else None,
            "farm_id": self.farm_id,
            "plot_id": self.plot_id,
            "plot_name": self.plot.name if self.plot else None,
            "device_id": self.device_id,
            "device_name": self.device.name if self.device else None,
            "reading_id": self.reading_id,
            "water_log_id": self.water_log_id,
            "action_type": self.action_type,
            "status": self.status,
            "observed_value": float(self.observed_value),
            "water_dispatched_liters": float(self.water_dispatched_liters or 0),
            "summary": self.summary,
            "executed_at": self.executed_at.isoformat() if self.executed_at else None,
        }
