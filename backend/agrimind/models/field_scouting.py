"""Phase 6 Precision Field Scouting Missions & Geotagged Observations ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class ScoutingMission(TimestampMixin, db.Model):
    """Structured field inspection mission assigned to a scout/field officer on a farm plot."""

    __tablename__ = "scouting_missions"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="CASCADE"), nullable=False, index=True)
    assigned_scout_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    created_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    signed_off_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    mission_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    title = db.Column(db.String(160), nullable=False)
    target_focus = db.Column(db.String(40), nullable=False, default="pest_infestation")
    scheduled_date = db.Column(db.Date, nullable=False, index=True)
    priority = db.Column(db.String(20), nullable=False, default="normal", index=True)
    status = db.Column(db.String(20), nullable=False, default="planned", index=True)
    findings_summary = db.Column(db.Text, nullable=True)
    signed_off_at = db.Column(db.DateTime, nullable=True)

    farm = db.relationship("Farm")
    plot = db.relationship("FarmPlot")
    assigned_scout = db.relationship("User", foreign_keys=[assigned_scout_id])
    observations = db.relationship(
        "ScoutingObservation",
        back_populates="mission",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )

    def to_dict(self, include_observations: bool = True) -> dict:
        obs_list = self.observations.order_by(ScoutingObservation.id.asc()).all()
        max_sev = max((o.severity_score for o in obs_list), default=0)
        data = {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "plot_id": self.plot_id,
            "plot_name": self.plot.name if self.plot else None,
            "assigned_scout_id": self.assigned_scout_id,
            "assigned_scout_name": self.assigned_scout.full_name if self.assigned_scout else None,
            "created_by_id": self.created_by_id,
            "mission_code": self.mission_code,
            "title": self.title,
            "target_focus": self.target_focus,
            "scheduled_date": self.scheduled_date.isoformat() if self.scheduled_date else None,
            "priority": self.priority,
            "status": self.status,
            "findings_summary": self.findings_summary,
            "signed_off_by_id": self.signed_off_by_id,
            "signed_off_at": self.signed_off_at.isoformat() if self.signed_off_at else None,
            "observations_count": len(obs_list),
            "max_severity_score": max_sev,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if include_observations:
            data["observations"] = [o.to_dict() for o in obs_list]
        return data


class ScoutingObservation(TimestampMixin, db.Model):
    """Individual geotagged field observation recorded during a scouting mission."""

    __tablename__ = "scouting_observations"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    mission_id = db.Column(
        BIGINT_PK, db.ForeignKey("scouting_missions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    zone_id = db.Column(BIGINT_PK, db.ForeignKey("plot_geo_zones.id", ondelete="SET NULL"), nullable=True, index=True)
    recorded_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    category = db.Column(db.String(40), nullable=False, index=True)
    severity_score = db.Column(db.Integer, nullable=False, default=2)
    affected_area_pct = db.Column(db.Numeric(5, 2), nullable=False, default=10.0)
    latitude = db.Column(db.Numeric(9, 6), nullable=True)
    longitude = db.Column(db.Numeric(9, 6), nullable=True)
    recommended_intervention = db.Column(db.String(250), nullable=True)
    notes = db.Column(db.Text, nullable=True)

    mission = db.relationship("ScoutingMission", back_populates="observations")
    zone = db.relationship("PlotGeoZone")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "mission_id": self.mission_id,
            "zone_id": self.zone_id,
            "zone_code": self.zone.zone_code if self.zone else None,
            "recorded_by_id": self.recorded_by_id,
            "category": self.category,
            "severity_score": self.severity_score,
            "affected_area_pct": float(self.affected_area_pct),
            "latitude": float(self.latitude) if self.latitude is not None else None,
            "longitude": float(self.longitude) if self.longitude is not None else None,
            "recommended_intervention": self.recommended_intervention,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
