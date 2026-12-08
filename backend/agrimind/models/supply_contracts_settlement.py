"""FPO cooperative pool pro-rata payout settlement model."""

from __future__ import annotations

from datetime import UTC, datetime

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


def _utc_now() -> datetime:
    return datetime.now(UTC)


class CooperativePoolSettlement(TimestampMixin, db.Model):
    """Records finalized FPO cooperative pool sale proceeds and per-farm distributions."""

    __tablename__ = "cooperative_pool_settlements"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    pool_id = db.Column(
        BIGINT_PK,
        db.ForeignKey("cooperative_pool_offers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    settled_by_id = db.Column(
        BIGINT_PK,
        db.ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    settlement_code = db.Column(db.String(40), nullable=False, unique=True)
    buyer_name = db.Column(db.String(160), nullable=False)
    final_price_per_kg = db.Column(db.Float, nullable=False)
    total_quantity_kg = db.Column(db.Float, nullable=False)
    gross_proceeds = db.Column(db.Float, nullable=False)
    commission_pct = db.Column(db.Float, nullable=False, default=2.5)
    commission_amount = db.Column(db.Float, nullable=False)
    net_distributable_amount = db.Column(db.Float, nullable=False)
    member_payouts_json = db.Column(db.JSON, nullable=False, default=list)
    settled_at = db.Column(db.DateTime, nullable=False, default=_utc_now, index=True)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "pool_id": self.pool_id,
            "settled_by_id": self.settled_by_id,
            "settlement_code": self.settlement_code,
            "buyer_name": self.buyer_name,
            "final_price_per_kg": self.final_price_per_kg,
            "total_quantity_kg": self.total_quantity_kg,
            "gross_proceeds": self.gross_proceeds,
            "commission_pct": self.commission_pct,
            "commission_amount": self.commission_amount,
            "net_distributable_amount": self.net_distributable_amount,
            "member_payouts": list(self.member_payouts_json or []),
            "settled_at": self.settled_at.isoformat() if self.settled_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
