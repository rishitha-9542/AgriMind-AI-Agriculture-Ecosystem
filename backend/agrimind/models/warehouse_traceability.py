"""Phase 6 Post-Harvest Warehouse Storage Lots & Cryptographic Farm-to-Fork Traceability ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin, utcnow


class WarehouseStorageLot(TimestampMixin, db.Model):
    """Post-harvest storage batch with cold-chain/moisture tracking and traceability passport."""

    __tablename__ = "warehouse_storage_lots"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="SET NULL"), nullable=True, index=True)
    listing_id = db.Column(
        BIGINT_PK, db.ForeignKey("marketplace_listings.id", ondelete="SET NULL"), nullable=True, index=True
    )
    created_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    batch_code = db.Column(db.String(50), unique=True, nullable=False, index=True)
    warehouse_name = db.Column(db.String(140), nullable=False)
    crop_name = db.Column(db.String(100), nullable=False, index=True)
    variety = db.Column(db.String(100), nullable=True)
    storage_mode = db.Column(db.String(40), nullable=False, default="cold_room")
    quantity_kg = db.Column(db.Numeric(12, 2), nullable=False)
    remaining_kg = db.Column(db.Numeric(12, 2), nullable=False)
    target_temp_c = db.Column(db.Numeric(5, 2), nullable=False, default=4.0)
    current_temp_c = db.Column(db.Numeric(5, 2), nullable=False, default=4.0)
    humidity_pct = db.Column(db.Numeric(5, 2), nullable=False, default=65.0)
    moisture_pct = db.Column(db.Numeric(5, 2), nullable=True)
    spoilage_risk_pct = db.Column(db.Numeric(5, 2), nullable=False, default=2.0)
    stored_at = db.Column(db.Date, nullable=False)
    best_before_date = db.Column(db.Date, nullable=True)
    status = db.Column(db.String(20), nullable=False, default="stored", index=True)
    passport_hash = db.Column(db.String(64), nullable=False)

    farm = db.relationship("Farm")
    plot = db.relationship("FarmPlot")
    listing = db.relationship("MarketplaceListing")
    events = db.relationship(
        "TraceabilityEvent",
        back_populates="lot",
        cascade="all, delete-orphan",
        order_by="TraceabilityEvent.id.asc()",
    )

    def to_dict(self, include_events: bool = True) -> dict:
        data = {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "plot_id": self.plot_id,
            "plot_name": self.plot.name if self.plot else None,
            "listing_id": self.listing_id,
            "created_by_id": self.created_by_id,
            "batch_code": self.batch_code,
            "warehouse_name": self.warehouse_name,
            "crop_name": self.crop_name,
            "variety": self.variety,
            "storage_mode": self.storage_mode,
            "quantity_kg": float(self.quantity_kg),
            "remaining_kg": float(self.remaining_kg),
            "target_temp_c": float(self.target_temp_c),
            "current_temp_c": float(self.current_temp_c),
            "humidity_pct": float(self.humidity_pct),
            "moisture_pct": float(self.moisture_pct) if self.moisture_pct is not None else None,
            "spoilage_risk_pct": float(self.spoilage_risk_pct),
            "stored_at": self.stored_at.isoformat() if self.stored_at else None,
            "best_before_date": self.best_before_date.isoformat() if self.best_before_date else None,
            "status": self.status,
            "passport_hash": self.passport_hash,
            "events_count": len(self.events),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if include_events:
            data["events"] = [e.to_dict() for e in self.events]
        return data


class TraceabilityEvent(TimestampMixin, db.Model):
    """SHA-256 hash-linked custody event along the farm-to-fork supply chain."""

    __tablename__ = "traceability_events"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    lot_id = db.Column(
        BIGINT_PK, db.ForeignKey("warehouse_storage_lots.id", ondelete="CASCADE"), nullable=False, index=True
    )
    actor_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    event_stage = db.Column(db.String(40), nullable=False, index=True)
    location_name = db.Column(db.String(140), nullable=False)
    temperature_c = db.Column(db.Numeric(5, 2), nullable=True)
    notes = db.Column(db.String(300), nullable=True)
    previous_hash = db.Column(db.String(64), nullable=False)
    event_hash = db.Column(db.String(64), nullable=False, index=True)
    recorded_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    lot = db.relationship("WarehouseStorageLot", back_populates="events")
    actor = db.relationship("User", foreign_keys=[actor_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "lot_id": self.lot_id,
            "actor_id": self.actor_id,
            "actor_name": self.actor.full_name if self.actor else None,
            "event_stage": self.event_stage,
            "location_name": self.location_name,
            "temperature_c": float(self.temperature_c) if self.temperature_c is not None else None,
            "notes": self.notes,
            "previous_hash": self.previous_hash,
            "event_hash": self.event_hash,
            "recorded_at": self.recorded_at.isoformat() if self.recorded_at else None,
        }
