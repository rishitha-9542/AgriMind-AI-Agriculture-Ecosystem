"""Phase 6 Mobile Field Experience & Offline-First Sync Queue ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin, utcnow


class MobileFieldSyncBatch(TimestampMixin, db.Model):
    """Summary envelope for an offline-first field device synchronization upload."""

    __tablename__ = "mobile_field_sync_batches"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    user_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    device_label = db.Column(db.String(100), nullable=False, default="Mobile Browser")
    batch_uuid = db.Column(db.String(64), unique=True, nullable=False, index=True)
    received_items_count = db.Column(db.Integer, nullable=False, default=0)
    applied_items_count = db.Column(db.Integer, nullable=False, default=0)
    duplicate_skipped_count = db.Column(db.Integer, nullable=False, default=0)
    failed_items_count = db.Column(db.Integer, nullable=False, default=0)
    synced_at = db.Column(db.DateTime, default=utcnow, nullable=False, index=True)

    user = db.relationship("User", foreign_keys=[user_id])
    captures = db.relationship(
        "FieldQuickCapture",
        back_populates="batch",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "device_label": self.device_label,
            "batch_uuid": self.batch_uuid,
            "received_items_count": self.received_items_count,
            "applied_items_count": self.applied_items_count,
            "duplicate_skipped_count": self.duplicate_skipped_count,
            "failed_items_count": self.failed_items_count,
            "synced_at": self.synced_at.isoformat() if self.synced_at else None,
        }


class FieldQuickCapture(TimestampMixin, db.Model):
    """Idempotent offline-captured field observation, water log, or crop note."""

    __tablename__ = "field_quick_captures"
    __table_args__ = (
        db.UniqueConstraint("user_id", "offline_client_id", name="uq_field_capture_user_client"),
    )

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    batch_id = db.Column(
        BIGINT_PK, db.ForeignKey("mobile_field_sync_batches.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="SET NULL"), nullable=True, index=True)
    offline_client_id = db.Column(db.String(80), nullable=False)
    capture_type = db.Column(db.String(40), nullable=False, index=True)
    captured_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    latitude = db.Column(db.Numeric(9, 6), nullable=True)
    longitude = db.Column(db.Numeric(9, 6), nullable=True)
    payload_json = db.Column(db.JSON, nullable=False, default=dict)
    sync_status = db.Column(db.String(20), nullable=False, default="applied", index=True)
    target_entity_type = db.Column(db.String(60), nullable=True)
    target_entity_id = db.Column(BIGINT_PK, nullable=True)
    notes = db.Column(db.String(300), nullable=True)

    batch = db.relationship("MobileFieldSyncBatch", back_populates="captures")
    farm = db.relationship("Farm", foreign_keys=[farm_id])
    plot = db.relationship("FarmPlot", foreign_keys=[plot_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "batch_id": self.batch_id,
            "user_id": self.user_id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "plot_id": self.plot_id,
            "plot_name": self.plot.name if self.plot else None,
            "offline_client_id": self.offline_client_id,
            "capture_type": self.capture_type,
            "captured_at": self.captured_at.isoformat() if self.captured_at else None,
            "latitude": float(self.latitude) if self.latitude is not None else None,
            "longitude": float(self.longitude) if self.longitude is not None else None,
            "payload": self.payload_json or {},
            "sync_status": self.sync_status,
            "target_entity_type": self.target_entity_type,
            "target_entity_id": self.target_entity_id,
            "notes": self.notes,
        }
