"""Phase 9 Farm Workforce, Attendance Muster & Piece-Rate Payroll ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class FarmWorkerProfile(TimestampMixin, db.Model):
    """Registered permanent or seasonal agricultural worker."""

    __tablename__ = "farm_worker_profiles"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    worker_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    full_name = db.Column(db.String(120), nullable=False)
    skill_category = db.Column(db.String(50), nullable=False, default="general_field")
    daily_wage_inr = db.Column(db.Numeric(8, 2), nullable=False)
    piece_rate_per_kg_inr = db.Column(db.Numeric(7, 2), nullable=False, default=2.5)
    status = db.Column(db.String(30), nullable=False, default="active")

    farm = db.relationship("Farm", foreign_keys=[farm_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "worker_code": self.worker_code,
            "full_name": self.full_name,
            "skill_category": self.skill_category,
            "daily_wage_inr": float(self.daily_wage_inr),
            "piece_rate_per_kg_inr": float(self.piece_rate_per_kg_inr),
            "status": self.status,
        }


class WorkforceAttendanceLog(TimestampMixin, db.Model):
    """Daily muster attendance, hours worked & piece-rate harvest output."""

    __tablename__ = "workforce_attendance_logs"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    worker_id = db.Column(BIGINT_PK, db.ForeignKey("farm_worker_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    work_date = db.Column(db.Date, nullable=False, index=True)
    hours_worked = db.Column(db.Numeric(5, 2), nullable=False, default=8.0)
    harvest_kg = db.Column(db.Numeric(10, 2), nullable=False, default=0.0)
    earned_wage_inr = db.Column(db.Numeric(10, 2), nullable=False)
    task_label = db.Column(db.String(80), nullable=False, default="field_operations")

    worker = db.relationship("FarmWorkerProfile", foreign_keys=[worker_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "worker_id": self.worker_id,
            "worker_name": self.worker.full_name if self.worker else None,
            "farm_id": self.farm_id,
            "work_date": self.work_date.isoformat() if self.work_date else None,
            "hours_worked": float(self.hours_worked),
            "harvest_kg": float(self.harvest_kg),
            "earned_wage_inr": float(self.earned_wage_inr),
            "task_label": self.task_label,
        }


class WorkforcePayrollRun(TimestampMixin, db.Model):
    """Consolidated farm payroll settlement run auto-posted to Farm Finance."""

    __tablename__ = "workforce_payroll_runs"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    approved_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    run_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    period_start = db.Column(db.Date, nullable=False)
    period_end = db.Column(db.Date, nullable=False)
    total_gross_inr = db.Column(db.Numeric(12, 2), nullable=False)
    worker_count = db.Column(db.Integer, nullable=False)
    breakdown_json = db.Column(db.JSON, nullable=False, default=list)
    status = db.Column(db.String(30), nullable=False, default="disbursed")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "run_code": self.run_code,
            "period_start": self.period_start.isoformat() if self.period_start else None,
            "period_end": self.period_end.isoformat() if self.period_end else None,
            "total_gross_inr": float(self.total_gross_inr),
            "worker_count": self.worker_count,
            "breakdown": self.breakdown_json or [],
            "status": self.status,
        }
