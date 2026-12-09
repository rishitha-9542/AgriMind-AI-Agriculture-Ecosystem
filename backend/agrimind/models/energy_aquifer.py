"""Phase 9 Solar Microgrid, VFD Pump & Borewell Aquifer Sustainability ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class SolarPumpArray(TimestampMixin, db.Model):
    """Solar photovoltaic array & Variable-Frequency Drive (VFD) irrigation pump asset."""

    __tablename__ = "solar_pump_arrays"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    managed_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    array_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    rated_kwp = db.Column(db.Numeric(8, 2), nullable=False)
    pump_hp = db.Column(db.Numeric(6, 2), nullable=False)
    borewell_depth_m = db.Column(db.Numeric(7, 2), nullable=False, default=65.0)
    mppt_efficiency_pct = db.Column(db.Numeric(5, 2), nullable=False, default=96.5)
    grid_export_tariff_inr_kwh = db.Column(db.Numeric(6, 2), nullable=False, default=3.45)
    status = db.Column(db.String(30), nullable=False, default="active")

    farm = db.relationship("Farm", foreign_keys=[farm_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "array_code": self.array_code,
            "rated_kwp": float(self.rated_kwp),
            "pump_hp": float(self.pump_hp),
            "borewell_depth_m": float(self.borewell_depth_m),
            "mppt_efficiency_pct": float(self.mppt_efficiency_pct),
            "grid_export_tariff_inr_kwh": float(self.grid_export_tariff_inr_kwh),
            "status": self.status,
        }


class AquiferDrawdownLog(TimestampMixin, db.Model):
    """Borewell static vs dynamic water table & recharge sustainability telemetry."""

    __tablename__ = "aquifer_drawdown_logs"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    array_id = db.Column(BIGINT_PK, db.ForeignKey("solar_pump_arrays.id", ondelete="CASCADE"), nullable=False, index=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    log_date = db.Column(db.Date, nullable=False, index=True)
    static_water_level_m = db.Column(db.Numeric(7, 2), nullable=False)
    pumping_water_level_m = db.Column(db.Numeric(7, 2), nullable=False)
    drawdown_m = db.Column(db.Numeric(7, 2), nullable=False)
    extraction_m3 = db.Column(db.Numeric(10, 2), nullable=False)
    estimated_recharge_m3 = db.Column(db.Numeric(10, 2), nullable=False, default=0.0)
    sustainability_index = db.Column(db.Numeric(5, 2), nullable=False)
    stress_flag = db.Column(db.String(30), nullable=False, default="safe", index=True)

    array = db.relationship("SolarPumpArray", foreign_keys=[array_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "array_id": self.array_id,
            "array_code": self.array.array_code if self.array else None,
            "farm_id": self.farm_id,
            "log_date": self.log_date.isoformat() if self.log_date else None,
            "static_water_level_m": float(self.static_water_level_m),
            "pumping_water_level_m": float(self.pumping_water_level_m),
            "drawdown_m": float(self.drawdown_m),
            "extraction_m3": float(self.extraction_m3),
            "estimated_recharge_m3": float(self.estimated_recharge_m3),
            "sustainability_index": float(self.sustainability_index),
            "stress_flag": self.stress_flag,
        }


class NetMeteringFeedIn(TimestampMixin, db.Model):
    """Solar surplus grid feed-in & diesel displacement carbon savings log."""

    __tablename__ = "net_metering_feed_ins"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    array_id = db.Column(BIGINT_PK, db.ForeignKey("solar_pump_arrays.id", ondelete="CASCADE"), nullable=False, index=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    recorded_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    billing_date = db.Column(db.Date, nullable=False, index=True)
    generated_kwh = db.Column(db.Numeric(10, 2), nullable=False)
    self_consumed_kwh = db.Column(db.Numeric(10, 2), nullable=False)
    exported_kwh = db.Column(db.Numeric(10, 2), nullable=False)
    feed_in_revenue_inr = db.Column(db.Numeric(12, 2), nullable=False)
    co2_avoided_kg = db.Column(db.Numeric(10, 2), nullable=False)

    array = db.relationship("SolarPumpArray", foreign_keys=[array_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "array_id": self.array_id,
            "array_code": self.array.array_code if self.array else None,
            "farm_id": self.farm_id,
            "billing_date": self.billing_date.isoformat() if self.billing_date else None,
            "generated_kwh": float(self.generated_kwh),
            "self_consumed_kwh": float(self.self_consumed_kwh),
            "exported_kwh": float(self.exported_kwh),
            "feed_in_revenue_inr": float(self.feed_in_revenue_inr),
            "co2_avoided_kg": float(self.co2_avoided_kg),
        }
