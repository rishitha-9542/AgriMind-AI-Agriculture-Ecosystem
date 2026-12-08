"""Phase 6 Micro-Climate Weather Observations & Agronomic Advisory ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin, utcnow


class WeatherObservation(TimestampMixin, db.Model):
    """Observed or forecasted farm weather telemetry with ET0, GDD & spray-window indicators."""

    __tablename__ = "weather_observations"
    __table_args__ = (
        db.Index("ix_weather_obs_farm_date", "farm_id", "observed_date"),
    )

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    recorded_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    observed_date = db.Column(db.Date, nullable=False, index=True)
    record_kind = db.Column(db.String(20), nullable=False, default="observed", index=True)
    source = db.Column(db.String(40), nullable=False, default="farm_station")
    temp_min_c = db.Column(db.Numeric(5, 2), nullable=False)
    temp_max_c = db.Column(db.Numeric(5, 2), nullable=False)
    humidity_pct = db.Column(db.Numeric(5, 2), nullable=False)
    rainfall_mm = db.Column(db.Numeric(7, 2), nullable=False, default=0.0)
    wind_speed_kmh = db.Column(db.Numeric(6, 2), nullable=False, default=6.0)
    solar_radiation_mj_m2 = db.Column(db.Numeric(6, 2), nullable=True)
    et0_mm_day = db.Column(db.Numeric(6, 2), nullable=False)
    gdd_base10 = db.Column(db.Numeric(6, 2), nullable=False)
    heat_stress_index = db.Column(db.Numeric(6, 2), nullable=False)
    spray_window_status = db.Column(db.String(20), nullable=False, default="optimal", index=True)
    notes = db.Column(db.String(300), nullable=True)

    farm = db.relationship("Farm")
    recorded_by = db.relationship("User", foreign_keys=[recorded_by_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "recorded_by_id": self.recorded_by_id,
            "observed_date": self.observed_date.isoformat() if self.observed_date else None,
            "record_kind": self.record_kind,
            "source": self.source,
            "temp_min_c": float(self.temp_min_c),
            "temp_max_c": float(self.temp_max_c),
            "humidity_pct": float(self.humidity_pct),
            "rainfall_mm": float(self.rainfall_mm),
            "wind_speed_kmh": float(self.wind_speed_kmh),
            "solar_radiation_mj_m2": (
                float(self.solar_radiation_mj_m2) if self.solar_radiation_mj_m2 is not None else None
            ),
            "et0_mm_day": float(self.et0_mm_day),
            "gdd_base10": float(self.gdd_base10),
            "heat_stress_index": float(self.heat_stress_index),
            "spray_window_status": self.spray_window_status,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class WeatherAdvisory(TimestampMixin, db.Model):
    """Actionable field advisory generated from weather thresholds or expert forecast reviews."""

    __tablename__ = "weather_advisories"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="SET NULL"), nullable=True, index=True)
    observation_id = db.Column(
        BIGINT_PK, db.ForeignKey("weather_observations.id", ondelete="SET NULL"), nullable=True, index=True
    )
    issued_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    acknowledged_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    advisory_type = db.Column(db.String(40), nullable=False, index=True)
    severity = db.Column(db.String(20), nullable=False, default="warning", index=True)
    valid_from = db.Column(db.Date, nullable=False)
    valid_until = db.Column(db.Date, nullable=False)
    headline = db.Column(db.String(180), nullable=False)
    recommended_action = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="active", index=True)
    acknowledged_at = db.Column(db.DateTime, nullable=True)

    farm = db.relationship("Farm")
    plot = db.relationship("FarmPlot")
    observation = db.relationship("WeatherObservation")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "plot_id": self.plot_id,
            "plot_name": self.plot.name if self.plot else None,
            "observation_id": self.observation_id,
            "issued_by_id": self.issued_by_id,
            "acknowledged_by_id": self.acknowledged_by_id,
            "advisory_type": self.advisory_type,
            "severity": self.severity,
            "valid_from": self.valid_from.isoformat() if self.valid_from else None,
            "valid_until": self.valid_until.isoformat() if self.valid_until else None,
            "headline": self.headline,
            "recommended_action": self.recommended_action,
            "status": self.status,
            "acknowledged_at": self.acknowledged_at.isoformat() if self.acknowledged_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class MicroclimateThresholdEvent(TimestampMixin, db.Model):
    """Frost, heatwave, high-humidity blight, or gale wind event flagged across IoT & Weather."""

    __tablename__ = "microclimate_threshold_events"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    detected_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    hazard_kind = db.Column(db.String(40), nullable=False, index=True)
    severity = db.Column(db.String(20), nullable=False, default="warning", index=True)
    observed_value = db.Column(db.Numeric(8, 2), nullable=False)
    threshold_value = db.Column(db.Numeric(8, 2), nullable=False)
    source = db.Column(db.String(40), nullable=False, default="weather_observation")
    mitigation_advice = db.Column(db.String(300), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="active", index=True)
    detected_at = db.Column(db.DateTime, default=utcnow, nullable=False, index=True)

    farm = db.relationship("Farm", foreign_keys=[farm_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "hazard_kind": self.hazard_kind,
            "severity": self.severity,
            "observed_value": float(self.observed_value),
            "threshold_value": float(self.threshold_value),
            "source": self.source,
            "mitigation_advice": self.mitigation_advice,
            "status": self.status,
            "detected_at": self.detected_at.isoformat() if self.detected_at else None,
        }
