"""ORM model for persistent Logistics Cold-Chain Excursion Alerts."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class ColdChainAlert(TimestampMixin, db.Model):
    """Alert generated when a cold-chain checkpoint temperature exceeds target threshold."""

    __tablename__ = "logistics_cold_chain_alerts"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    shipment_id = db.Column(
        BIGINT_PK, db.ForeignKey("logistics_shipments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    checkpoint_id = db.Column(
        BIGINT_PK, db.ForeignKey("shipment_checkpoints.id", ondelete="SET NULL"), nullable=True, index=True
    )
    acknowledged_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    recorded_temp_c = db.Column(db.Numeric(5, 2), nullable=False)
    target_temp_c = db.Column(db.Numeric(5, 2), nullable=False)
    severity = db.Column(db.String(20), nullable=False, default="warning", index=True)
    status = db.Column(db.String(20), nullable=False, default="open", index=True)
    resolution_notes = db.Column(db.String(300), nullable=True)
    acknowledged_at = db.Column(db.DateTime, nullable=True)

    shipment = db.relationship("LogisticsShipment", foreign_keys=[shipment_id])
    acknowledged_by = db.relationship("User", foreign_keys=[acknowledged_by_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "shipment_id": self.shipment_id,
            "shipment_code": self.shipment.shipment_code if self.shipment else None,
            "checkpoint_id": self.checkpoint_id,
            "recorded_temp_c": float(self.recorded_temp_c),
            "target_temp_c": float(self.target_temp_c),
            "excursion_delta_c": round(float(self.recorded_temp_c) - float(self.target_temp_c), 2),
            "severity": self.severity,
            "status": self.status,
            "resolution_notes": self.resolution_notes,
            "acknowledged_by_name": self.acknowledged_by.full_name if self.acknowledged_by else None,
            "acknowledged_at": self.acknowledged_at.isoformat() if self.acknowledged_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
