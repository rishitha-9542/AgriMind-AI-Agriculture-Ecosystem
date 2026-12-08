"""Phase 6 Agronomic Calendar Work Orders & Harvest Readiness Evaluation ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class FieldTask(TimestampMixin, db.Model):
    """Scheduled or generated field crew work order anchored to a farm plot & growth stage."""

    __tablename__ = "field_tasks"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="CASCADE"), nullable=False, index=True)
    assigned_to_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    created_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    task_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    title = db.Column(db.String(160), nullable=False)
    crop_name = db.Column(db.String(80), nullable=False, index=True)
    growth_stage = db.Column(db.String(60), nullable=True)
    task_type = db.Column(db.String(40), nullable=False, index=True)
    priority = db.Column(db.String(20), nullable=False, default="normal", index=True)
    due_date = db.Column(db.Date, nullable=False, index=True)
    completed_at = db.Column(db.DateTime, nullable=True)
    estimated_labor_hours = db.Column(db.Numeric(8, 2), nullable=False, default=2.0)
    actual_labor_hours = db.Column(db.Numeric(8, 2), nullable=True)
    crew_size = db.Column(db.Integer, nullable=False, default=1)
    estimated_cost_inr = db.Column(db.Numeric(10, 2), nullable=False, default=0.0)
    checklist_json = db.Column(db.JSON, nullable=False, default=list)
    status = db.Column(db.String(20), nullable=False, default="scheduled", index=True)
    notes = db.Column(db.Text, nullable=True)

    farm = db.relationship("Farm", foreign_keys=[farm_id])
    plot = db.relationship("FarmPlot", foreign_keys=[plot_id])
    assigned_to = db.relationship("User", foreign_keys=[assigned_to_id])
    created_by = db.relationship("User", foreign_keys=[created_by_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "plot_id": self.plot_id,
            "plot_name": self.plot.name if self.plot else None,
            "assigned_to_id": self.assigned_to_id,
            "assigned_to_name": self.assigned_to.full_name if self.assigned_to else None,
            "task_code": self.task_code,
            "title": self.title,
            "crop_name": self.crop_name,
            "growth_stage": self.growth_stage,
            "task_type": self.task_type,
            "priority": self.priority,
            "due_date": self.due_date.isoformat() if self.due_date else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "estimated_labor_hours": float(self.estimated_labor_hours),
            "actual_labor_hours": float(self.actual_labor_hours) if self.actual_labor_hours is not None else None,
            "crew_size": self.crew_size,
            "estimated_cost_inr": float(self.estimated_cost_inr),
            "checklist": self.checklist_json or [],
            "status": self.status,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class HarvestReadinessCheck(TimestampMixin, db.Model):
    """Multi-factor crop maturity, GDD, rainfall, and storage readiness evaluation."""

    __tablename__ = "harvest_readiness_checks"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="CASCADE"), nullable=False, index=True)
    evaluated_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    crop_name = db.Column(db.String(80), nullable=False)
    sowing_date = db.Column(db.Date, nullable=False)
    evaluation_date = db.Column(db.Date, nullable=False, index=True)
    days_since_sowing = db.Column(db.Integer, nullable=False)
    accumulated_gdd = db.Column(db.Numeric(8, 2), nullable=False)
    target_gdd = db.Column(db.Numeric(8, 2), nullable=False)
    soil_moisture_pct = db.Column(db.Numeric(5, 2), nullable=True)
    forecast_rain_mm = db.Column(db.Numeric(7, 2), nullable=False, default=0.0)
    readiness_score = db.Column(db.Numeric(5, 2), nullable=False)
    readiness_status = db.Column(db.String(40), nullable=False, index=True)
    estimated_yield_kg = db.Column(db.Numeric(12, 2), nullable=False)
    warehouse_capacity_ok = db.Column(db.Boolean, nullable=False, default=True)
    recommended_action = db.Column(db.Text, nullable=False)
    details_json = db.Column(db.JSON, nullable=False, default=dict)

    farm = db.relationship("Farm", foreign_keys=[farm_id])
    plot = db.relationship("FarmPlot", foreign_keys=[plot_id])
    evaluated_by = db.relationship("User", foreign_keys=[evaluated_by_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "plot_id": self.plot_id,
            "plot_name": self.plot.name if self.plot else None,
            "crop_name": self.crop_name,
            "sowing_date": self.sowing_date.isoformat() if self.sowing_date else None,
            "evaluation_date": self.evaluation_date.isoformat() if self.evaluation_date else None,
            "days_since_sowing": self.days_since_sowing,
            "accumulated_gdd": float(self.accumulated_gdd),
            "target_gdd": float(self.target_gdd),
            "soil_moisture_pct": float(self.soil_moisture_pct) if self.soil_moisture_pct is not None else None,
            "forecast_rain_mm": float(self.forecast_rain_mm),
            "readiness_score": float(self.readiness_score),
            "readiness_status": self.readiness_status,
            "estimated_yield_kg": float(self.estimated_yield_kg),
            "warehouse_capacity_ok": self.warehouse_capacity_ok,
            "recommended_action": self.recommended_action,
            "details": self.details_json or {},
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
