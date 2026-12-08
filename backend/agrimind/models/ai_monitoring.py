"""Phase 7A AI Model Production Health Snapshots & Version Monitoring ORM model."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin, utcnow


class MLModelHealthSnapshot(TimestampMixin, db.Model):
    """Point-in-time production confidence, traffic volume, and artifact integrity snapshot."""

    __tablename__ = "ml_model_health_snapshots"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    ml_model_id = db.Column(BIGINT_PK, db.ForeignKey("ml_models.id", ondelete="CASCADE"), nullable=False, index=True)
    captured_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    task_type = db.Column(db.String(50), nullable=False, index=True)
    model_version = db.Column(db.String(40), nullable=False)
    predictions_total = db.Column(db.Integer, nullable=False, default=0)
    avg_confidence = db.Column(db.Numeric(5, 4), nullable=False, default=0.0)
    low_confidence_count = db.Column(db.Integer, nullable=False, default=0)
    low_confidence_rate_pct = db.Column(db.Numeric(5, 2), nullable=False, default=0.0)
    health_status = db.Column(db.String(30), nullable=False, default="healthy", index=True)
    artifact_verified = db.Column(db.Boolean, nullable=False, default=True)
    snapshot_meta_json = db.Column(db.JSON, nullable=False, default=dict)
    captured_at = db.Column(db.DateTime, default=utcnow, nullable=False, index=True)

    ml_model = db.relationship("MLModel", foreign_keys=[ml_model_id])
    captured_by = db.relationship("User", foreign_keys=[captured_by_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "ml_model_id": self.ml_model_id,
            "captured_by_id": self.captured_by_id,
            "task_type": self.task_type,
            "model_version": self.model_version,
            "predictions_total": self.predictions_total,
            "avg_confidence": float(self.avg_confidence),
            "low_confidence_count": self.low_confidence_count,
            "low_confidence_rate_pct": float(self.low_confidence_rate_pct),
            "health_status": self.health_status,
            "artifact_verified": self.artifact_verified,
            "snapshot_meta": self.snapshot_meta_json or {},
            "captured_at": self.captured_at.isoformat() if self.captured_at else None,
        }
