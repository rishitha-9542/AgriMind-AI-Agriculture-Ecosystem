"""Phase 6 Enterprise Data Quality Diagnostics & SLA Breach Incident ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin, utcnow


class DataQualityCheckRun(TimestampMixin, db.Model):
    """Snapshot of platform-wide agronomic, telemetry, and compliance hygiene checks."""

    __tablename__ = "data_quality_check_runs"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    executed_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    scope = db.Column(db.String(40), nullable=False, default="platform")
    overall_score_pct = db.Column(db.Numeric(5, 2), nullable=False)
    total_issues_found = db.Column(db.Integer, nullable=False, default=0)
    critical_issues_count = db.Column(db.Integer, nullable=False, default=0)
    checks_breakdown_json = db.Column(db.JSON, nullable=False, default=list)
    executed_at = db.Column(db.DateTime, default=utcnow, nullable=False, index=True)

    executed_by = db.relationship("User", foreign_keys=[executed_by_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "executed_by_id": self.executed_by_id,
            "scope": self.scope,
            "overall_score_pct": float(self.overall_score_pct),
            "total_issues_found": self.total_issues_found,
            "critical_issues_count": self.critical_issues_count,
            "checks_breakdown": self.checks_breakdown_json or [],
            "executed_at": self.executed_at.isoformat() if self.executed_at else None,
        }


class SlaBreachIncident(TimestampMixin, db.Model):
    """Tracked governance or operational SLA violation surfaced by diagnostics."""

    __tablename__ = "sla_breach_incidents"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="SET NULL"), nullable=True, index=True)
    opened_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    resolved_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    incident_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    category = db.Column(db.String(50), nullable=False, index=True)
    severity = db.Column(db.String(20), nullable=False, default="warning", index=True)
    entity_type = db.Column(db.String(60), nullable=False, index=True)
    entity_id = db.Column(BIGINT_PK, nullable=False)
    title = db.Column(db.String(180), nullable=False)
    details_json = db.Column(db.JSON, nullable=False, default=dict)
    status = db.Column(db.String(20), nullable=False, default="open", index=True)
    resolution_notes = db.Column(db.String(400), nullable=True)
    resolved_at = db.Column(db.DateTime, nullable=True)

    farm = db.relationship("Farm", foreign_keys=[farm_id])
    opened_by = db.relationship("User", foreign_keys=[opened_by_id])
    resolved_by = db.relationship("User", foreign_keys=[resolved_by_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "incident_code": self.incident_code,
            "category": self.category,
            "severity": self.severity,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "title": self.title,
            "details": self.details_json or {},
            "status": self.status,
            "resolution_notes": self.resolution_notes,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
