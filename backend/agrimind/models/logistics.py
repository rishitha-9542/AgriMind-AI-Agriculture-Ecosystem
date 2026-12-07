"""ORM models for Agricultural Logistics Fleet, Shipments, and Telemetry Checkpoints."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class LogisticsVehicle(TimestampMixin, db.Model):
    """Registered transport vehicle or cold-chain carrier for farm produce."""

    __tablename__ = "logistics_vehicles"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    owner_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    vehicle_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    registration_number = db.Column(db.String(40), nullable=False)
    vehicle_type = db.Column(db.String(40), nullable=False, default="mini_truck", index=True)
    capacity_kg = db.Column(db.Numeric(10, 2), nullable=False)
    is_refrigerated = db.Column(db.Boolean, nullable=False, default=False)
    driver_name = db.Column(db.String(120), nullable=False)
    driver_phone = db.Column(db.String(40), nullable=True)
    base_district = db.Column(db.String(80), nullable=True, index=True)
    rate_per_km = db.Column(db.Numeric(8, 2), nullable=False, default=18.0)
    status = db.Column(db.String(30), nullable=False, default="available", index=True)

    owner = db.relationship("User", foreign_keys=[owner_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "owner_id": self.owner_id,
            "owner_name": self.owner.full_name if self.owner else None,
            "vehicle_code": self.vehicle_code,
            "registration_number": self.registration_number,
            "vehicle_type": self.vehicle_type,
            "capacity_kg": float(self.capacity_kg),
            "is_refrigerated": self.is_refrigerated,
            "driver_name": self.driver_name,
            "driver_phone": self.driver_phone,
            "base_district": self.base_district,
            "rate_per_km": float(self.rate_per_km),
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class LogisticsShipment(TimestampMixin, db.Model):
    """Scheduled or active shipment transporting agricultural goods between locations."""

    __tablename__ = "logistics_shipments"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    shipment_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    created_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    vehicle_id = db.Column(BIGINT_PK, db.ForeignKey("logistics_vehicles.id", ondelete="SET NULL"), nullable=True, index=True)
    order_id = db.Column(BIGINT_PK, db.ForeignKey("marketplace_orders.id", ondelete="SET NULL"), nullable=True, index=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="SET NULL"), nullable=True, index=True)

    origin_location = db.Column(db.String(180), nullable=False)
    destination_location = db.Column(db.String(180), nullable=False)
    cargo_description = db.Column(db.String(180), nullable=False)
    cargo_weight_kg = db.Column(db.Numeric(10, 2), nullable=False)
    distance_km = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    estimated_cost = db.Column(db.Numeric(12, 2), nullable=False, default=0)

    requires_cold_chain = db.Column(db.Boolean, nullable=False, default=False)
    target_temp_c = db.Column(db.Numeric(5, 2), nullable=True)

    scheduled_pickup_at = db.Column(db.DateTime, nullable=False, index=True)
    expected_delivery_at = db.Column(db.DateTime, nullable=True)
    actual_pickup_at = db.Column(db.DateTime, nullable=True)
    delivered_at = db.Column(db.DateTime, nullable=True)
    status = db.Column(db.String(30), nullable=False, default="scheduled", index=True)
    notes = db.Column(db.Text, nullable=True)

    created_by = db.relationship("User", foreign_keys=[created_by_id])
    vehicle = db.relationship("LogisticsVehicle", foreign_keys=[vehicle_id])
    order = db.relationship("MarketplaceOrder", foreign_keys=[order_id])
    farm = db.relationship("Farm", foreign_keys=[farm_id])
    checkpoints = db.relationship(
        "ShipmentCheckpoint",
        back_populates="shipment",
        cascade="all, delete-orphan",
        order_by="ShipmentCheckpoint.recorded_at.asc(), ShipmentCheckpoint.id.asc()",
    )

    def to_dict(self, include_checkpoints: bool = False) -> dict:
        payload = {
            "id": self.id,
            "shipment_code": self.shipment_code,
            "created_by_id": self.created_by_id,
            "created_by_name": self.created_by.full_name if self.created_by else None,
            "vehicle_id": self.vehicle_id,
            "vehicle_code": self.vehicle.vehicle_code if self.vehicle else None,
            "driver_name": self.vehicle.driver_name if self.vehicle else None,
            "order_id": self.order_id,
            "order_number": self.order.order_number if self.order else None,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "origin_location": self.origin_location,
            "destination_location": self.destination_location,
            "cargo_description": self.cargo_description,
            "cargo_weight_kg": float(self.cargo_weight_kg),
            "distance_km": float(self.distance_km),
            "estimated_cost": float(self.estimated_cost),
            "requires_cold_chain": self.requires_cold_chain,
            "target_temp_c": float(self.target_temp_c) if self.target_temp_c is not None else None,
            "scheduled_pickup_at": self.scheduled_pickup_at.isoformat() if self.scheduled_pickup_at else None,
            "expected_delivery_at": self.expected_delivery_at.isoformat() if self.expected_delivery_at else None,
            "actual_pickup_at": self.actual_pickup_at.isoformat() if self.actual_pickup_at else None,
            "delivered_at": self.delivered_at.isoformat() if self.delivered_at else None,
            "status": self.status,
            "notes": self.notes,
            "checkpoint_count": len(self.checkpoints) if self.checkpoints is not None else 0,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_checkpoints:
            payload["checkpoints"] = [cp.to_dict() for cp in self.checkpoints]
        return payload


class ShipmentCheckpoint(TimestampMixin, db.Model):
    """Transit checkpoint or cold-chain telemetry log entry for a shipment."""

    __tablename__ = "shipment_checkpoints"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    shipment_id = db.Column(BIGINT_PK, db.ForeignKey("logistics_shipments.id", ondelete="CASCADE"), nullable=False, index=True)
    recorded_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    location_name = db.Column(db.String(160), nullable=False)
    latitude = db.Column(db.Numeric(9, 6), nullable=True)
    longitude = db.Column(db.Numeric(9, 6), nullable=True)
    checkpoint_status = db.Column(db.String(30), nullable=False)
    temperature_c = db.Column(db.Numeric(5, 2), nullable=True)
    notes = db.Column(db.Text, nullable=True)
    recorded_at = db.Column(db.DateTime, nullable=False, index=True)

    shipment = db.relationship("LogisticsShipment", back_populates="checkpoints")
    recorded_by = db.relationship("User", foreign_keys=[recorded_by_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "shipment_id": self.shipment_id,
            "recorded_by_id": self.recorded_by_id,
            "recorded_by_name": self.recorded_by.full_name if self.recorded_by else None,
            "location_name": self.location_name,
            "latitude": float(self.latitude) if self.latitude is not None else None,
            "longitude": float(self.longitude) if self.longitude is not None else None,
            "checkpoint_status": self.checkpoint_status,
            "temperature_c": float(self.temperature_c) if self.temperature_c is not None else None,
            "notes": self.notes,
            "recorded_at": self.recorded_at.isoformat() if self.recorded_at else None,
        }
