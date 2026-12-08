"""Carbon credit batch tranche allocation and buyer registry transfer ledger model."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin, utcnow


class CarbonCreditTransfer(TimestampMixin, db.Model):
    """Tracks partial or full buyer carbon credit transfers against a CarbonCreditBatch."""

    __tablename__ = "carbon_credit_transfers"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    batch_id = db.Column(
        BIGINT_PK,
        db.ForeignKey("carbon_credit_batches.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    farm_id = db.Column(
        BIGINT_PK,
        db.ForeignKey("farms.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    executed_by_id = db.Column(
        BIGINT_PK,
        db.ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    transfer_code = db.Column(db.String(40), nullable=False, unique=True)
    buyer_entity = db.Column(db.String(160), nullable=False)
    tonnes_transferred = db.Column(db.Float, nullable=False)
    unit_price_inr = db.Column(db.Float, nullable=False)
    total_consideration_inr = db.Column(db.Float, nullable=False)
    registry_certificate_hash = db.Column(db.String(64), nullable=False)
    finance_tx_id = db.Column(
        BIGINT_PK,
        db.ForeignKey("finance_transactions.id", ondelete="SET NULL"),
        nullable=True,
    )
    transferred_at = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)

    batch = db.relationship("CarbonCreditBatch", foreign_keys=[batch_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "batch_id": self.batch_id,
            "batch_serial_number": self.batch.serial_number if self.batch else None,
            "farm_id": self.farm_id,
            "executed_by_id": self.executed_by_id,
            "transfer_code": self.transfer_code,
            "buyer_entity": self.buyer_entity,
            "tonnes_transferred": self.tonnes_transferred,
            "unit_price_inr": self.unit_price_inr,
            "total_consideration_inr": self.total_consideration_inr,
            "registry_certificate_hash": self.registry_certificate_hash,
            "finance_tx_id": self.finance_tx_id,
            "transferred_at": self.transferred_at.isoformat() if self.transferred_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
