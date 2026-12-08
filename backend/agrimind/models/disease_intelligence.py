"""Phase 6 Regional Disease Outbreak & FRAC Anti-Resistance Spray Protocol ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class DiseaseOutbreakAlert(TimestampMixin, db.Model):
    """District or farm-scoped crop disease outbreak signal aggregated from AI scans & weather."""

    __tablename__ = "disease_outbreak_alerts"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="SET NULL"), nullable=True, index=True)
    detected_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    district = db.Column(db.String(100), nullable=False, index=True)
    state = db.Column(db.String(100), nullable=False, index=True)
    crop_name = db.Column(db.String(100), nullable=False, index=True)
    disease_name = db.Column(db.String(140), nullable=False, index=True)
    confirmed_cases_count = db.Column(db.Integer, nullable=False, default=1)
    epidemic_risk_score = db.Column(db.Numeric(5, 2), nullable=False)
    weather_risk_factor = db.Column(db.Numeric(4, 2), nullable=False, default=1.0)
    severity_tier = db.Column(db.String(20), nullable=False, default="moderate", index=True)
    status = db.Column(db.String(20), nullable=False, default="active", index=True)
    advisory_summary = db.Column(db.Text, nullable=False)

    farm = db.relationship("Farm")
    protocols = db.relationship("PreventiveSprayProtocol", back_populates="outbreak_alert")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "detected_by_id": self.detected_by_id,
            "district": self.district,
            "state": self.state,
            "crop_name": self.crop_name,
            "disease_name": self.disease_name,
            "confirmed_cases_count": self.confirmed_cases_count,
            "epidemic_risk_score": float(self.epidemic_risk_score),
            "weather_risk_factor": float(self.weather_risk_factor),
            "severity_tier": self.severity_tier,
            "status": self.status,
            "advisory_summary": self.advisory_summary,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class PreventiveSprayProtocol(TimestampMixin, db.Model):
    """Non-repeating FRAC/IRAC mode-of-action preventive spray rotation protocol."""

    __tablename__ = "preventive_spray_protocols"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="SET NULL"), nullable=True, index=True)
    outbreak_alert_id = db.Column(
        BIGINT_PK, db.ForeignKey("disease_outbreak_alerts.id", ondelete="SET NULL"), nullable=True, index=True
    )
    created_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    crop_name = db.Column(db.String(100), nullable=False)
    target_disease = db.Column(db.String(140), nullable=False)
    protocol_name = db.Column(db.String(160), nullable=False)
    application_steps_json = db.Column(db.JSON, nullable=False)
    frac_codes_used_json = db.Column(db.JSON, nullable=False)
    spray_window_status = db.Column(db.String(20), nullable=False, default="optimal")
    completed_steps_count = db.Column(db.Integer, nullable=False, default=0)
    total_steps_count = db.Column(db.Integer, nullable=False, default=3)
    status = db.Column(db.String(20), nullable=False, default="planned", index=True)

    farm = db.relationship("Farm")
    plot = db.relationship("FarmPlot")
    outbreak_alert = db.relationship("DiseaseOutbreakAlert", back_populates="protocols")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "plot_id": self.plot_id,
            "plot_name": self.plot.name if self.plot else None,
            "outbreak_alert_id": self.outbreak_alert_id,
            "created_by_id": self.created_by_id,
            "crop_name": self.crop_name,
            "target_disease": self.target_disease,
            "protocol_name": self.protocol_name,
            "application_steps": self.application_steps_json or [],
            "frac_codes_used": self.frac_codes_used_json or [],
            "spray_window_status": self.spray_window_status,
            "completed_steps_count": self.completed_steps_count,
            "total_steps_count": self.total_steps_count,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
