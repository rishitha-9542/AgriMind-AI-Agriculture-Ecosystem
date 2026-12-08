"""ORM models for Irrigation Scheduling and Water Consumption Management."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin, utcnow


class IrrigationSchedule(TimestampMixin, db.Model):
    """Recurring or one-time irrigation schedule tied to a farm plot."""

    __tablename__ = "irrigation_schedules"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    schedule_code = db.Column(db.String(50), unique=True, nullable=False, index=True)
    title = db.Column(db.String(120), nullable=False)
    crop_name = db.Column(db.String(80), nullable=True)
    irrigation_method = db.Column(db.String(40), nullable=False, default="Drip")
    frequency = db.Column(db.String(40), nullable=False, default="every_3_days")
    interval_days = db.Column(db.Integer, nullable=False, default=3)

    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=True)
    preferred_time = db.Column(db.String(20), nullable=False, default="06:00")
    duration_minutes = db.Column(db.Integer, nullable=False, default=45)
    planned_liters = db.Column(db.Numeric(12, 2), nullable=False)

    status = db.Column(db.String(30), nullable=False, default="active", index=True)
    next_run_date = db.Column(db.Date, nullable=True, index=True)
    last_run_at = db.Column(db.DateTime, nullable=True)
    notes = db.Column(db.Text, nullable=True)

    farm = db.relationship("Farm", foreign_keys=[farm_id])
    plot = db.relationship("FarmPlot", foreign_keys=[plot_id])
    created_by = db.relationship("User", foreign_keys=[created_by_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "plot_id": self.plot_id,
            "plot_name": self.plot.name if self.plot else None,
            "plot_code": self.plot.plot_code if self.plot else None,
            "created_by_id": self.created_by_id,
            "created_by_name": self.created_by.full_name if self.created_by else None,
            "schedule_code": self.schedule_code,
            "title": self.title,
            "crop_name": self.crop_name,
            "irrigation_method": self.irrigation_method,
            "frequency": self.frequency,
            "interval_days": self.interval_days,
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "end_date": self.end_date.isoformat() if self.end_date else None,
            "preferred_time": self.preferred_time,
            "duration_minutes": self.duration_minutes,
            "planned_liters": float(self.planned_liters),
            "status": self.status,
            "next_run_date": self.next_run_date.isoformat() if self.next_run_date else None,
            "last_run_at": self.last_run_at.isoformat() if self.last_run_at else None,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class WaterConsumptionLog(TimestampMixin, db.Model):
    """Measured irrigation water application event for a plot."""

    __tablename__ = "water_consumption_logs"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="CASCADE"), nullable=False, index=True)
    schedule_id = db.Column(BIGINT_PK, db.ForeignKey("irrigation_schedules.id", ondelete="SET NULL"), nullable=True, index=True)
    logged_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    log_code = db.Column(db.String(50), unique=True, nullable=False, index=True)
    irrigated_date = db.Column(db.Date, nullable=False, index=True)
    water_source = db.Column(db.String(40), nullable=False, default="borewell", index=True)
    irrigation_method = db.Column(db.String(40), nullable=False, default="Drip")
    volume_liters = db.Column(db.Numeric(12, 2), nullable=False)
    duration_minutes = db.Column(db.Integer, nullable=False, default=45)
    flow_rate_lpm = db.Column(db.Numeric(10, 2), nullable=True)
    moisture_before_pct = db.Column(db.Numeric(5, 2), nullable=True)
    moisture_after_pct = db.Column(db.Numeric(5, 2), nullable=True)
    pump_energy_kwh = db.Column(db.Numeric(8, 2), nullable=True)
    notes = db.Column(db.Text, nullable=True)

    farm = db.relationship("Farm", foreign_keys=[farm_id])
    plot = db.relationship("FarmPlot", foreign_keys=[plot_id])
    schedule = db.relationship("IrrigationSchedule", foreign_keys=[schedule_id])
    logged_by = db.relationship("User", foreign_keys=[logged_by_id])

    def to_dict(self) -> dict:
        before = float(self.moisture_before_pct) if self.moisture_before_pct is not None else None
        after = float(self.moisture_after_pct) if self.moisture_after_pct is not None else None
        moisture_gain = round(after - before, 2) if before is not None and after is not None else None
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "plot_id": self.plot_id,
            "plot_name": self.plot.name if self.plot else None,
            "schedule_id": self.schedule_id,
            "schedule_code": self.schedule.schedule_code if self.schedule else None,
            "logged_by_id": self.logged_by_id,
            "logged_by_name": self.logged_by.full_name if self.logged_by else None,
            "log_code": self.log_code,
            "irrigated_date": self.irrigated_date.isoformat() if self.irrigated_date else None,
            "water_source": self.water_source,
            "irrigation_method": self.irrigation_method,
            "volume_liters": float(self.volume_liters),
            "duration_minutes": self.duration_minutes,
            "flow_rate_lpm": float(self.flow_rate_lpm) if self.flow_rate_lpm is not None else None,
            "moisture_before_pct": before,
            "moisture_after_pct": after,
            "moisture_gain_pct": moisture_gain,
            "pump_energy_kwh": float(self.pump_energy_kwh) if self.pump_energy_kwh is not None else None,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class WaterSourceBudget(TimestampMixin, db.Model):
    """Water allocation quota and alert threshold per farm and source."""

    __tablename__ = "water_budgets"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    water_source = db.Column(db.String(40), nullable=False, default="borewell", index=True)
    period_type = db.Column(db.String(30), nullable=False, default="monthly")
    period_start = db.Column(db.Date, nullable=False, index=True)
    period_end = db.Column(db.Date, nullable=False, index=True)
    allocated_liters = db.Column(db.Numeric(14, 2), nullable=False)
    alert_threshold_pct = db.Column(db.Integer, nullable=False, default=80)
    notes = db.Column(db.Text, nullable=True)

    farm = db.relationship("Farm", foreign_keys=[farm_id])
    created_by = db.relationship("User", foreign_keys=[created_by_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "created_by_id": self.created_by_id,
            "water_source": self.water_source,
            "period_type": self.period_type,
            "period_start": self.period_start.isoformat() if self.period_start else None,
            "period_end": self.period_end.isoformat() if self.period_end else None,
            "allocated_liters": float(self.allocated_liters),
            "alert_threshold_pct": self.alert_threshold_pct,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class PumpEnergyTelemetry(TimestampMixin, db.Model):
    """Water pump power consumption, specific energy, and cavitation diagnostics telemetry."""

    __tablename__ = "pump_energy_telemetry"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="SET NULL"), nullable=True, index=True)
    device_id = db.Column(BIGINT_PK, db.ForeignKey("iot_devices.id", ondelete="SET NULL"), nullable=True, index=True)
    recorded_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    pump_name = db.Column(db.String(100), nullable=False)
    energy_source = db.Column(db.String(30), nullable=False, default="solar", index=True)
    runtime_minutes = db.Column(db.Integer, nullable=False)
    power_kw = db.Column(db.Numeric(6, 2), nullable=False)
    energy_kwh = db.Column(db.Numeric(10, 3), nullable=False)
    water_pumped_liters = db.Column(db.Numeric(12, 2), nullable=False)
    specific_energy_kwh_per_1000l = db.Column(db.Numeric(8, 3), nullable=False)
    cavitation_alert = db.Column(db.Boolean, nullable=False, default=False, index=True)
    energy_cost_inr = db.Column(db.Numeric(10, 2), nullable=False, default=0.0)
    recorded_at = db.Column(db.DateTime, default=utcnow, nullable=False, index=True)

    farm = db.relationship("Farm", foreign_keys=[farm_id])
    plot = db.relationship("FarmPlot", foreign_keys=[plot_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "plot_id": self.plot_id,
            "plot_name": self.plot.name if self.plot else None,
            "device_id": self.device_id,
            "pump_name": self.pump_name,
            "energy_source": self.energy_source,
            "runtime_minutes": self.runtime_minutes,
            "power_kw": float(self.power_kw),
            "energy_kwh": float(self.energy_kwh),
            "water_pumped_liters": float(self.water_pumped_liters),
            "specific_energy_kwh_per_1000l": float(self.specific_energy_kwh_per_1000l),
            "cavitation_alert": self.cavitation_alert,
            "energy_cost_inr": float(self.energy_cost_inr),
            "recorded_at": self.recorded_at.isoformat() if self.recorded_at else None,
        }


class FertigationRecipeRun(TimestampMixin, db.Model):
    """EC/pH target-controlled fertigation concentrate dosing and injection run."""

    __tablename__ = "fertigation_recipe_runs"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="CASCADE"), nullable=False, index=True)
    fertilizer_item_id = db.Column(
        BIGINT_PK, db.ForeignKey("fertilizer_inventory_items.id", ondelete="SET NULL"), nullable=True
    )
    created_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    recipe_name = db.Column(db.String(120), nullable=False)
    crop_stage = db.Column(db.String(40), nullable=False, default="vegetative")
    target_ec_ds_m = db.Column(db.Numeric(5, 2), nullable=False)
    target_ph = db.Column(db.Numeric(4, 2), nullable=False)
    observed_ec_ds_m = db.Column(db.Numeric(5, 2), nullable=True)
    observed_ph = db.Column(db.Numeric(4, 2), nullable=True)
    tank_volume_liters = db.Column(db.Numeric(10, 2), nullable=False)
    concentrate_kg = db.Column(db.Numeric(8, 2), nullable=False)
    dilution_ratio_str = db.Column(db.String(40), nullable=False, default="1:100")
    ec_deviation_status = db.Column(db.String(30), nullable=False, default="optimal", index=True)
    injected_at = db.Column(db.DateTime, default=utcnow, nullable=False, index=True)

    farm = db.relationship("Farm", foreign_keys=[farm_id])
    plot = db.relationship("FarmPlot", foreign_keys=[plot_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "plot_id": self.plot_id,
            "plot_name": self.plot.name if self.plot else None,
            "recipe_name": self.recipe_name,
            "crop_stage": self.crop_stage,
            "target_ec_ds_m": float(self.target_ec_ds_m),
            "target_ph": float(self.target_ph),
            "observed_ec_ds_m": float(self.observed_ec_ds_m) if self.observed_ec_ds_m is not None else None,
            "observed_ph": float(self.observed_ph) if self.observed_ph is not None else None,
            "tank_volume_liters": float(self.tank_volume_liters),
            "concentrate_kg": float(self.concentrate_kg),
            "dilution_ratio_str": self.dilution_ratio_str,
            "ec_deviation_status": self.ec_deviation_status,
            "injected_at": self.injected_at.isoformat() if self.injected_at else None,
        }
