"""Phase 6 Enterprise Reporting Definitions, Report Runs, and Tenant Quota ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin, utcnow


class ReportDefinition(TimestampMixin, db.Model):
    """Scheduled or reusable enterprise compliance and KPI report template."""

    __tablename__ = "report_definitions"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    created_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    report_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    title = db.Column(db.String(160), nullable=False)
    report_domain = db.Column(db.String(50), nullable=False, index=True)
    cadence = db.Column(db.String(20), nullable=False, default="weekly")
    output_format = db.Column(db.String(15), nullable=False, default="csv")
    filter_config_json = db.Column(db.JSON, nullable=False, default=dict)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    last_run_at = db.Column(db.DateTime, nullable=True)

    created_by = db.relationship("User", foreign_keys=[created_by_id])
    runs = db.relationship(
        "GeneratedReportRun",
        back_populates="definition",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "created_by_id": self.created_by_id,
            "report_code": self.report_code,
            "title": self.title,
            "report_domain": self.report_domain,
            "cadence": self.cadence,
            "output_format": self.output_format,
            "filter_config": self.filter_config_json or {},
            "is_active": self.is_active,
            "last_run_at": self.last_run_at.isoformat() if self.last_run_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class GeneratedReportRun(TimestampMixin, db.Model):
    """Point-in-time snapshot generated across platform telemetry, farms, and finance."""

    __tablename__ = "generated_report_runs"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    definition_id = db.Column(
        BIGINT_PK, db.ForeignKey("report_definitions.id", ondelete="CASCADE"), nullable=True, index=True
    )
    triggered_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    report_domain = db.Column(db.String(50), nullable=False, index=True)
    status = db.Column(db.String(20), nullable=False, default="completed")
    row_count = db.Column(db.Integer, nullable=False, default=0)
    summary_metrics_json = db.Column(db.JSON, nullable=False, default=dict)
    snapshot_rows_json = db.Column(db.JSON, nullable=False, default=list)
    generated_at = db.Column(db.DateTime, default=utcnow, nullable=False, index=True)

    definition = db.relationship("ReportDefinition", back_populates="runs")
    triggered_by = db.relationship("User", foreign_keys=[triggered_by_id])

    def to_dict(self, include_rows: bool = True) -> dict:
        data = {
            "id": self.id,
            "definition_id": self.definition_id,
            "definition_title": self.definition.title if self.definition else None,
            "triggered_by_id": self.triggered_by_id,
            "report_domain": self.report_domain,
            "status": self.status,
            "row_count": self.row_count,
            "summary_metrics": self.summary_metrics_json or {},
            "generated_at": self.generated_at.isoformat() if self.generated_at else None,
        }
        if include_rows:
            data["rows"] = self.snapshot_rows_json or []
        return data


class OrganizationQuota(TimestampMixin, db.Model):
    """Platform-wide tenant resource ceilings, retention, and API rate budgets."""

    __tablename__ = "organization_quotas"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    updated_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    tier_name = db.Column(db.String(60), nullable=False, default="enterprise_standard")
    max_farms = db.Column(db.Integer, nullable=False, default=500)
    max_plots = db.Column(db.Integer, nullable=False, default=2500)
    max_iot_devices = db.Column(db.Integer, nullable=False, default=5000)
    max_users = db.Column(db.Integer, nullable=False, default=1000)
    api_rate_limit_rpm = db.Column(db.Integer, nullable=False, default=600)
    retention_days = db.Column(db.Integer, nullable=False, default=365)
    notes = db.Column(db.String(300), nullable=True)

    updated_by = db.relationship("User", foreign_keys=[updated_by_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "tier_name": self.tier_name,
            "max_farms": self.max_farms,
            "max_plots": self.max_plots,
            "max_iot_devices": self.max_iot_devices,
            "max_users": self.max_users,
            "api_rate_limit_rpm": self.api_rate_limit_rpm,
            "retention_days": self.retention_days,
            "notes": self.notes,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
