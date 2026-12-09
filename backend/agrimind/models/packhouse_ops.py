"""Phase 9 Cold-Chain Packhouse, Pre-Cooling & FEFO Dispatch ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class PackhouseFacility(TimestampMixin, db.Model):
    """Registered cold-storage / grading packhouse facility."""

    __tablename__ = "packhouse_facilities"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    managed_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    facility_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    name = db.Column(db.String(140), nullable=False)
    chamber_count = db.Column(db.Integer, nullable=False, default=2)
    capacity_tonnes = db.Column(db.Numeric(10, 2), nullable=False)
    refrigerant_type = db.Column(db.String(40), nullable=False, default="R-717_Ammonia")
    rated_cop = db.Column(db.Numeric(5, 2), nullable=False, default=3.2)
    status = db.Column(db.String(30), nullable=False, default="operational", index=True)

    farm = db.relationship("Farm", foreign_keys=[farm_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "facility_code": self.facility_code,
            "name": self.name,
            "chamber_count": self.chamber_count,
            "capacity_tonnes": float(self.capacity_tonnes),
            "refrigerant_type": self.refrigerant_type,
            "rated_cop": float(self.rated_cop),
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class PreCoolingBatch(TimestampMixin, db.Model):
    """Field-heat removal pre-cooling batch with Q10 kinetic quality tracking."""

    __tablename__ = "precooling_batches"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    facility_id = db.Column(BIGINT_PK, db.ForeignKey("packhouse_facilities.id", ondelete="CASCADE"), nullable=False, index=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    batch_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    commodity = db.Column(db.String(60), nullable=False, index=True)
    mass_tonnes = db.Column(db.Numeric(9, 2), nullable=False)
    pulp_entry_temp_c = db.Column(db.Numeric(5, 2), nullable=False)
    target_core_temp_c = db.Column(db.Numeric(5, 2), nullable=False)
    cooling_method = db.Column(db.String(40), nullable=False, default="forced_air")
    remaining_shelf_days = db.Column(db.Numeric(7, 2), nullable=False, default=14.0)
    quality_score_pct = db.Column(db.Numeric(5, 2), nullable=False, default=95.0)
    dispatch_priority = db.Column(db.String(30), nullable=False, default="normal", index=True)
    status = db.Column(db.String(30), nullable=False, default="cooling", index=True)

    facility = db.relationship("PackhouseFacility", foreign_keys=[facility_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "facility_id": self.facility_id,
            "facility_name": self.facility.name if self.facility else None,
            "farm_id": self.farm_id,
            "batch_code": self.batch_code,
            "commodity": self.commodity,
            "mass_tonnes": float(self.mass_tonnes),
            "pulp_entry_temp_c": float(self.pulp_entry_temp_c),
            "target_core_temp_c": float(self.target_core_temp_c),
            "cooling_method": self.cooling_method,
            "remaining_shelf_days": float(self.remaining_shelf_days),
            "quality_score_pct": float(self.quality_score_pct),
            "dispatch_priority": self.dispatch_priority,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class ColdChamberTelemetry(TimestampMixin, db.Model):
    """Hourly chamber temperature, RH%, door-open & compressor kWh log."""

    __tablename__ = "cold_chamber_telemetry"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    facility_id = db.Column(BIGINT_PK, db.ForeignKey("packhouse_facilities.id", ondelete="CASCADE"), nullable=False, index=True)
    batch_id = db.Column(BIGINT_PK, db.ForeignKey("precooling_batches.id", ondelete="SET NULL"), nullable=True, index=True)
    chamber_code = db.Column(db.String(30), nullable=False)
    chamber_temp_c = db.Column(db.Numeric(5, 2), nullable=False)
    relative_humidity_pct = db.Column(db.Numeric(5, 2), nullable=False)
    compressor_kwh = db.Column(db.Numeric(8, 2), nullable=False, default=12.0)
    door_open_minutes = db.Column(db.Integer, nullable=False, default=0)
    recorded_at = db.Column(db.DateTime, nullable=False, index=True)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "facility_id": self.facility_id,
            "batch_id": self.batch_id,
            "chamber_code": self.chamber_code,
            "chamber_temp_c": float(self.chamber_temp_c),
            "relative_humidity_pct": float(self.relative_humidity_pct),
            "compressor_kwh": float(self.compressor_kwh),
            "door_open_minutes": self.door_open_minutes,
            "recorded_at": self.recorded_at.isoformat() if self.recorded_at else None,
        }


class PackhouseDispatchManifest(TimestampMixin, db.Model):
    """FEFO-ordered refrigerated dispatch manifest releasing cooled batches."""

    __tablename__ = "packhouse_dispatch_manifests"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    batch_id = db.Column(BIGINT_PK, db.ForeignKey("precooling_batches.id", ondelete="CASCADE"), nullable=False, index=True)
    facility_id = db.Column(BIGINT_PK, db.ForeignKey("packhouse_facilities.id", ondelete="CASCADE"), nullable=False, index=True)
    dispatched_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    manifest_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    buyer_destination = db.Column(db.String(160), nullable=False)
    dispatched_tonnes = db.Column(db.Numeric(9, 2), nullable=False)
    reefer_setpoint_c = db.Column(db.Numeric(5, 2), nullable=False)
    fefo_rank_score = db.Column(db.Numeric(6, 2), nullable=False, default=100.0)
    dispatched_at = db.Column(db.DateTime, nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "batch_id": self.batch_id,
            "facility_id": self.facility_id,
            "manifest_code": self.manifest_code,
            "buyer_destination": self.buyer_destination,
            "dispatched_tonnes": float(self.dispatched_tonnes),
            "reefer_setpoint_c": float(self.reefer_setpoint_c),
            "fefo_rank_score": float(self.fefo_rank_score),
            "dispatched_at": self.dispatched_at.isoformat() if self.dispatched_at else None,
        }
