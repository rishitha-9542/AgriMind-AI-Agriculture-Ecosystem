"""ORM models for Irrigation Scheduling and Water Consumption Management."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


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
