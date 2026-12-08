"""Signed cross-module automation webhook delivery receipt model."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin, utcnow


class AutomationWebhookDelivery(TimestampMixin, db.Model):
    """Stores HMAC-SHA256 signed webhook dispatches and verification digests."""

    __tablename__ = "automation_webhook_deliveries"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    rule_id = db.Column(
        BIGINT_PK,
        db.ForeignKey("automation_rules.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    dispatched_by_id = db.Column(
        BIGINT_PK,
        db.ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    delivery_uid = db.Column(db.String(40), nullable=False, unique=True)
    target_url = db.Column(db.String(300), nullable=False)
    signature_header = db.Column(db.String(100), nullable=False)
    payload_sha256 = db.Column(db.String(64), nullable=False)
    payload_json = db.Column(db.JSON, nullable=False, default=dict)
    status = db.Column(db.String(30), nullable=False, default="signed_queued")
    dispatched_at = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "rule_id": self.rule_id,
            "dispatched_by_id": self.dispatched_by_id,
            "delivery_uid": self.delivery_uid,
            "target_url": self.target_url,
            "signature_header": self.signature_header,
            "payload_sha256": self.payload_sha256,
            "payload": dict(self.payload_json or {}),
            "status": self.status,
            "dispatched_at": self.dispatched_at.isoformat() if self.dispatched_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
