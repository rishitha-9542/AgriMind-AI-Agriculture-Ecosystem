"""Phase 6 Harvest Forward Contracts, Cooperative FPO Pools & Mandi Price Benchmark ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class ForwardContract(TimestampMixin, db.Model):
    """Pre-harvest guaranteed price & volume off-take agreement."""

    __tablename__ = "forward_contracts"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    buyer_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    seller_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="SET NULL"), nullable=True, index=True)
    contract_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    crop_name = db.Column(db.String(100), nullable=False, index=True)
    quality_grade = db.Column(db.String(40), nullable=False, default="Grade A")
    contracted_quantity_kg = db.Column(db.Numeric(12, 2), nullable=False)
    fulfilled_quantity_kg = db.Column(db.Numeric(12, 2), nullable=False, default=0.0)
    guaranteed_price_per_kg = db.Column(db.Numeric(10, 2), nullable=False)
    advance_deposit_amount = db.Column(db.Numeric(12, 2), nullable=False, default=0.0)
    delivery_window_start = db.Column(db.Date, nullable=False)
    delivery_window_end = db.Column(db.Date, nullable=False)
    delivery_district = db.Column(db.String(100), nullable=False)
    status = db.Column(db.String(30), nullable=False, default="open", index=True)
    terms_notes = db.Column(db.Text, nullable=True)

    buyer = db.relationship("User", foreign_keys=[buyer_id])
    seller = db.relationship("User", foreign_keys=[seller_id])
    farm = db.relationship("Farm")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "buyer_id": self.buyer_id,
            "buyer_name": self.buyer.full_name if self.buyer else None,
            "seller_id": self.seller_id,
            "seller_name": self.seller.full_name if self.seller else None,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "contract_code": self.contract_code,
            "crop_name": self.crop_name,
            "quality_grade": self.quality_grade,
            "contracted_quantity_kg": float(self.contracted_quantity_kg),
            "fulfilled_quantity_kg": float(self.fulfilled_quantity_kg),
            "guaranteed_price_per_kg": float(self.guaranteed_price_per_kg),
            "total_contract_value": round(float(self.contracted_quantity_kg) * float(self.guaranteed_price_per_kg), 2),
            "advance_deposit_amount": float(self.advance_deposit_amount),
            "delivery_window_start": self.delivery_window_start.isoformat() if self.delivery_window_start else None,
            "delivery_window_end": self.delivery_window_end.isoformat() if self.delivery_window_end else None,
            "delivery_district": self.delivery_district,
            "status": self.status,
            "terms_notes": self.terms_notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class CooperativePoolOffer(TimestampMixin, db.Model):
    """FPO collective crop aggregation pool combining smaller farm harvests for bulk buyers."""

    __tablename__ = "cooperative_pool_offers"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    coordinator_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    pool_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    title = db.Column(db.String(160), nullable=False)
    crop_name = db.Column(db.String(100), nullable=False, index=True)
    district = db.Column(db.String(100), nullable=False, index=True)
    target_quantity_kg = db.Column(db.Numeric(12, 2), nullable=False)
    committed_quantity_kg = db.Column(db.Numeric(12, 2), nullable=False, default=0.0)
    floor_price_per_kg = db.Column(db.Numeric(10, 2), nullable=False)
    closing_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(30), nullable=False, default="collecting", index=True)
    members_json = db.Column(db.JSON, nullable=False, default=list)

    coordinator = db.relationship("User", foreign_keys=[coordinator_id])

    def to_dict(self) -> dict:
        target = max(1.0, float(self.target_quantity_kg))
        committed = float(self.committed_quantity_kg)
        return {
            "id": self.id,
            "coordinator_id": self.coordinator_id,
            "coordinator_name": self.coordinator.full_name if self.coordinator else None,
            "pool_code": self.pool_code,
            "title": self.title,
            "crop_name": self.crop_name,
            "district": self.district,
            "target_quantity_kg": float(self.target_quantity_kg),
            "committed_quantity_kg": committed,
            "fill_pct": round(min(100.0, (committed / target) * 100.0), 1),
            "floor_price_per_kg": float(self.floor_price_per_kg),
            "closing_date": self.closing_date.isoformat() if self.closing_date else None,
            "status": self.status,
            "members": self.members_json or [],
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class MandiPriceBenchmark(TimestampMixin, db.Model):
    """Regional APMC/Mandi spot market price benchmark for produce price parity."""

    __tablename__ = "mandi_price_benchmarks"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    recorded_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    market_name = db.Column(db.String(140), nullable=False)
    district = db.Column(db.String(100), nullable=False, index=True)
    state = db.Column(db.String(100), nullable=False)
    crop_name = db.Column(db.String(100), nullable=False, index=True)
    variety = db.Column(db.String(100), nullable=True)
    price_date = db.Column(db.Date, nullable=False, index=True)
    min_price_quintal = db.Column(db.Numeric(10, 2), nullable=False)
    modal_price_quintal = db.Column(db.Numeric(10, 2), nullable=False)
    max_price_quintal = db.Column(db.Numeric(10, 2), nullable=False)
    arrival_tonnes = db.Column(db.Numeric(10, 2), nullable=False, default=10.0)

    def to_dict(self) -> dict:
        modal = float(self.modal_price_quintal)
        return {
            "id": self.id,
            "market_name": self.market_name,
            "district": self.district,
            "state": self.state,
            "crop_name": self.crop_name,
            "variety": self.variety,
            "price_date": self.price_date.isoformat() if self.price_date else None,
            "min_price_quintal": float(self.min_price_quintal),
            "modal_price_quintal": modal,
            "modal_price_per_kg": round(modal / 100.0, 2),
            "max_price_quintal": float(self.max_price_quintal),
            "arrival_tonnes": float(self.arrival_tonnes),
        }
