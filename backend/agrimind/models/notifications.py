"""Phase 6 Unified Notification Center & Alert Preferences ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class Notification(TimestampMixin, db.Model):
    """Cross-domain operational alert delivered to a user's AgriMind inbox."""

    __tablename__ = "notifications"
    __table_args__ = (
        db.Index("ix_notifications_user_read", "user_id", "is_read"),
        db.Index("ix_notifications_user_dedup", "user_id", "dedup_key"),
    )

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    user_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="SET NULL"), nullable=True, index=True)
    category = db.Column(db.String(40), nullable=False, default="system", index=True)
    severity = db.Column(db.String(20), nullable=False, default="info", index=True)
    title = db.Column(db.String(180), nullable=False)
    message = db.Column(db.Text, nullable=False)
    action_url = db.Column(db.String(240), nullable=True)
    source_entity_type = db.Column(db.String(60), nullable=True, index=True)
    source_entity_id = db.Column(BIGINT_PK, nullable=True)
    dedup_key = db.Column(db.String(120), nullable=True)
    channel = db.Column(db.String(30), nullable=False, default="in_app")
    is_read = db.Column(db.Boolean, nullable=False, default=False, index=True)
    read_at = db.Column(db.DateTime, nullable=True)
    is_archived = db.Column(db.Boolean, nullable=False, default=False, index=True)
    metadata_json = db.Column(db.JSON, nullable=True)

    user = db.relationship("User", foreign_keys=[user_id])
    farm = db.relationship("Farm", foreign_keys=[farm_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "category": self.category,
            "severity": self.severity,
            "title": self.title,
            "message": self.message,
            "action_url": self.action_url,
            "source_entity_type": self.source_entity_type,
            "source_entity_id": self.source_entity_id,
            "dedup_key": self.dedup_key,
            "channel": self.channel,
            "is_read": self.is_read,
            "read_at": self.read_at.isoformat() if self.read_at else None,
            "is_archived": self.is_archived,
            "metadata": self.metadata_json or {},
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class NotificationPreference(TimestampMixin, db.Model):
    """Per-user alert delivery rules, quiet hours, and muted categories."""

    __tablename__ = "notification_preferences"
    __table_args__ = (
        db.UniqueConstraint("user_id", name="uq_notification_preferences_user"),
    )

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    user_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    in_app_enabled = db.Column(db.Boolean, nullable=False, default=True)
    email_digest_enabled = db.Column(db.Boolean, nullable=False, default=True)
    sms_critical_enabled = db.Column(db.Boolean, nullable=False, default=False)
    min_severity = db.Column(db.String(20), nullable=False, default="info")
    digest_frequency = db.Column(db.String(20), nullable=False, default="daily")
    quiet_hours_start = db.Column(db.String(5), nullable=True)
    quiet_hours_end = db.Column(db.String(5), nullable=True)
    muted_categories_json = db.Column(db.JSON, nullable=False, default=list)

    user = db.relationship("User", foreign_keys=[user_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "in_app_enabled": self.in_app_enabled,
            "email_digest_enabled": self.email_digest_enabled,
            "sms_critical_enabled": self.sms_critical_enabled,
            "min_severity": self.min_severity,
            "digest_frequency": self.digest_frequency,
            "quiet_hours_start": self.quiet_hours_start,
            "quiet_hours_end": self.quiet_hours_end,
            "muted_categories": self.muted_categories_json or [],
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
