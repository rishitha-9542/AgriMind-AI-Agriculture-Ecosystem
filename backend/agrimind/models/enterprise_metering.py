"""Tenant resource metering and AI/IoT quota utilization snapshot model."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin, utcnow


class TenantUsageSnapshot(TimestampMixin, db.Model):
    """Stores point-in-time platform metering rollups against configured OrganizationQuota ceilings."""

    __tablename__ = "tenant_usage_snapshots"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    quota_id = db.Column(
        BIGINT_PK,
        db.ForeignKey("organization_quotas.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    captured_by_id = db.Column(
        BIGINT_PK,
        db.ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    snapshot_code = db.Column(db.String(40), nullable=False, unique=True)
    tier_name = db.Column(db.String(60), nullable=False)
    farms_count = db.Column(db.Integer, nullable=False, default=0)
    plots_count = db.Column(db.Integer, nullable=False, default=0)
    iot_devices_count = db.Column(db.Integer, nullable=False, default=0)
    users_count = db.Column(db.Integer, nullable=False, default=0)
    ai_recommendations_count = db.Column(db.Integer, nullable=False, default=0)
    disease_detections_count = db.Column(db.Integer, nullable=False, default=0)
    storage_estimate_mb = db.Column(db.Float, nullable=False, default=0.0)
    peak_utilization_pct = db.Column(db.Float, nullable=False, default=0.0)
    breached_limits_json = db.Column(db.JSON, nullable=False, default=list)
    captured_at = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "quota_id": self.quota_id,
            "captured_by_id": self.captured_by_id,
            "snapshot_code": self.snapshot_code,
            "tier_name": self.tier_name,
            "farms_count": self.farms_count,
            "plots_count": self.plots_count,
            "iot_devices_count": self.iot_devices_count,
            "users_count": self.users_count,
            "ai_recommendations_count": self.ai_recommendations_count,
            "disease_detections_count": self.disease_detections_count,
            "storage_estimate_mb": self.storage_estimate_mb,
            "peak_utilization_pct": self.peak_utilization_pct,
            "breached_limits": list(self.breached_limits_json or []),
            "captured_at": self.captured_at.isoformat() if self.captured_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
