"""Business logic for Agricultural Logistics fleet management, dispatches, and transit telemetry."""

from datetime import datetime, timezone
from decimal import Decimal
import uuid

from agrimind.common.errors import ApiError
from agrimind.common.pagination import paginate_query
from agrimind.extensions import db
from agrimind.models.farm import Farm
from agrimind.models.logistics import LogisticsShipment, LogisticsVehicle, ShipmentCheckpoint
from agrimind.models.marketplace import MarketplaceOrder

ACTIVE_TRIP_STATUSES = {"picked_up", "in_transit", "out_for_delivery"}
TERMINAL_SHIPMENT_STATUSES = {"delivered", "cancelled"}


def _utcnow_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _to_naive_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is not None:
        return dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


class LogisticsService:
    @staticmethod
    def _ensure_manage_access(user, owner_or_creator_id: int) -> None:
        if user.role in ("admin", "field_officer") or owner_or_creator_id == user.id:
            return
        raise ApiError("Insufficient permissions for this logistics record.", status_code=403, code="FORBIDDEN")

    @staticmethod
    def list_vehicles(page: int, per_page: int, status: str | None = None, refrigerated_only: bool = False) -> dict:
        query = LogisticsVehicle.query
        if status:
            query = query.filter(LogisticsVehicle.status == status)
        if refrigerated_only:
            query = query.filter(LogisticsVehicle.is_refrigerated.is_(True))
        query = query.order_by(LogisticsVehicle.created_at.desc(), LogisticsVehicle.id.desc())
        return paginate_query(query, lambda v: v.to_dict(), page, per_page)

    @staticmethod
    def create_vehicle(user, payload: dict) -> dict:
        vehicle = LogisticsVehicle(
            owner_id=user.id,
            vehicle_code=f"VEH-{uuid.uuid4().hex[:8].upper()}",
            registration_number=payload["registration_number"].strip().upper(),
            vehicle_type=payload.get("vehicle_type", "mini_truck"),
            capacity_kg=Decimal(str(payload["capacity_kg"])),
            is_refrigerated=bool(payload.get("is_refrigerated", False)),
            driver_name=payload["driver_name"].strip(),
            driver_phone=payload.get("driver_phone"),
            base_district=payload.get("base_district"),
            rate_per_km=Decimal(str(payload.get("rate_per_km", 18.0))),
            status="available",
        )
        db.session.add(vehicle)
        db.session.commit()
        return vehicle.to_dict()

    @staticmethod
    def update_vehicle(user, vehicle_id: int, payload: dict) -> dict:
        vehicle = db.session.get(LogisticsVehicle, vehicle_id)
        if not vehicle:
            raise ApiError("Logistics vehicle not found.", status_code=404, code="VEHICLE_NOT_FOUND")
        LogisticsService._ensure_manage_access(user, vehicle.owner_id)
        for field in ("status", "driver_name", "driver_phone"):
            if field in payload:
                setattr(vehicle, field, payload[field])
        if "rate_per_km" in payload:
            vehicle.rate_per_km = Decimal(str(payload["rate_per_km"]))
        db.session.commit()
        return vehicle.to_dict()

    @staticmethod
    def list_shipments(user, page: int, per_page: int, status: str | None = None) -> dict:
        query = LogisticsShipment.query
        if user.role not in ("admin", "field_officer", "agronomist"):
            query = query.filter(LogisticsShipment.created_by_id == user.id)
        if status:
            query = query.filter(LogisticsShipment.status == status)
        query = query.order_by(LogisticsShipment.scheduled_pickup_at.desc(), LogisticsShipment.id.desc())
        return paginate_query(query, lambda s: s.to_dict(), page, per_page)

    @staticmethod
    def get_shipment(user, shipment_id: int) -> dict:
        shipment = db.session.get(LogisticsShipment, shipment_id)
        if not shipment:
            raise ApiError("Shipment not found.", status_code=404, code="SHIPMENT_NOT_FOUND")
        if user.role not in ("admin", "field_officer", "agronomist") and shipment.created_by_id != user.id:
            raise ApiError("You do not have access to this shipment.", status_code=403, code="FORBIDDEN")
        return shipment.to_dict(include_checkpoints=True)

    @staticmethod
    def create_shipment(user, payload: dict) -> dict:
        vehicle = None
        if payload.get("vehicle_id"):
            vehicle = db.session.get(LogisticsVehicle, payload["vehicle_id"])
            if not vehicle:
                raise ApiError("Assigned vehicle not found.", status_code=404, code="VEHICLE_NOT_FOUND")
            if vehicle.status in ("maintenance", "retired"):
                raise ApiError("Assigned vehicle is unavailable.", status_code=409, code="VEHICLE_UNAVAILABLE")
            if float(payload["cargo_weight_kg"]) > float(vehicle.capacity_kg):
                raise ApiError("Cargo weight exceeds vehicle capacity.", status_code=400, code="CAPACITY_EXCEEDED")
            if payload.get("requires_cold_chain") and not vehicle.is_refrigerated:
                raise ApiError("Cold-chain cargo requires a refrigerated vehicle.", status_code=400, code="REFRIGERATION_REQUIRED")

        if payload.get("order_id"):
            order = db.session.get(MarketplaceOrder, payload["order_id"])
            if not order:
                raise ApiError("Linked marketplace order not found.", status_code=404, code="ORDER_NOT_FOUND")

        if payload.get("farm_id"):
            farm = db.session.get(Farm, payload["farm_id"])
            if not farm:
                raise ApiError("Linked farm not found.", status_code=404, code="FARM_NOT_FOUND")

        distance_km = Decimal(str(payload.get("distance_km", 10.0)))
        rate = vehicle.rate_per_km if vehicle else Decimal("20.00")
        estimated_cost = (distance_km * rate).quantize(Decimal("0.01"))

        shipment = LogisticsShipment(
            shipment_code=f"SHP-{uuid.uuid4().hex[:8].upper()}",
            created_by_id=user.id,
            vehicle_id=vehicle.id if vehicle else None,
            order_id=payload.get("order_id"),
            farm_id=payload.get("farm_id"),
            origin_location=payload["origin_location"].strip(),
            destination_location=payload["destination_location"].strip(),
            cargo_description=payload["cargo_description"].strip(),
            cargo_weight_kg=Decimal(str(payload["cargo_weight_kg"])),
            distance_km=distance_km,
            estimated_cost=estimated_cost,
            requires_cold_chain=bool(payload.get("requires_cold_chain", False)),
            target_temp_c=Decimal(str(payload["target_temp_c"])) if payload.get("target_temp_c") is not None else None,
            scheduled_pickup_at=_to_naive_utc(payload["scheduled_pickup_at"]),
            expected_delivery_at=_to_naive_utc(payload.get("expected_delivery_at")),
            status="scheduled",
            notes=payload.get("notes"),
        )
        db.session.add(shipment)
        db.session.flush()

        initial_cp = ShipmentCheckpoint(
            shipment_id=shipment.id,
            recorded_by_id=user.id,
            location_name=shipment.origin_location,
            checkpoint_status="scheduled",
            temperature_c=shipment.target_temp_c,
            notes="Dispatch scheduled",
            recorded_at=_utcnow_naive(),
        )
        db.session.add(initial_cp)
        db.session.commit()
        return shipment.to_dict(include_checkpoints=True)

    @staticmethod
    def add_checkpoint(user, shipment_id: int, payload: dict) -> dict:
        shipment = db.session.get(LogisticsShipment, shipment_id)
        if not shipment:
            raise ApiError("Shipment not found.", status_code=404, code="SHIPMENT_NOT_FOUND")
        LogisticsService._ensure_manage_access(user, shipment.created_by_id)
        if shipment.status in TERMINAL_SHIPMENT_STATUSES:
            raise ApiError("Cannot update checkpoints on a completed or cancelled shipment.", status_code=409, code="SHIPMENT_CLOSED")

        new_status = payload["checkpoint_status"]
        recorded_at = _to_naive_utc(payload.get("recorded_at")) or _utcnow_naive()
        temp = Decimal(str(payload["temperature_c"])) if payload.get("temperature_c") is not None else None

        cp = ShipmentCheckpoint(
            shipment_id=shipment.id,
            recorded_by_id=user.id,
            location_name=payload["location_name"].strip(),
            latitude=Decimal(str(payload["latitude"])) if payload.get("latitude") is not None else None,
            longitude=Decimal(str(payload["longitude"])) if payload.get("longitude") is not None else None,
            checkpoint_status=new_status,
            temperature_c=temp,
            notes=payload.get("notes"),
            recorded_at=recorded_at,
        )
        db.session.add(cp)

        shipment.status = new_status
        if new_status == "picked_up" and not shipment.actual_pickup_at:
            shipment.actual_pickup_at = recorded_at
        elif new_status == "delivered":
            shipment.delivered_at = recorded_at
            if shipment.order and shipment.order.status not in ("delivered", "cancelled"):
                shipment.order.status = "delivered"
                shipment.order.delivered_at = recorded_at

        if shipment.vehicle:
            if new_status in ACTIVE_TRIP_STATUSES:
                shipment.vehicle.status = "on_trip"
            elif new_status in TERMINAL_SHIPMENT_STATUSES:
                shipment.vehicle.status = "available"

        db.session.commit()

        cold_chain_alert = bool(
            shipment.requires_cold_chain
            and shipment.target_temp_c is not None
            and temp is not None
            and temp > shipment.target_temp_c
        )
        result = shipment.to_dict(include_checkpoints=True)
        result["cold_chain_alert"] = cold_chain_alert
        return result

    @staticmethod
    def analytics(user) -> dict:
        vehicles = LogisticsVehicle.query.all()
        shipments_q = LogisticsShipment.query
        if user.role not in ("admin", "field_officer", "agronomist"):
            shipments_q = shipments_q.filter(LogisticsShipment.created_by_id == user.id)
        shipments = shipments_q.all()

        delivered = [s for s in shipments if s.status == "delivered"]
        on_time = 0
        for s in delivered:
            if not s.expected_delivery_at or (s.delivered_at and s.delivered_at <= s.expected_delivery_at):
                on_time += 1

        on_time_rate = round((on_time / len(delivered)) * 100, 1) if delivered else 100.0
        return {
            "total_vehicles": len(vehicles),
            "available_vehicles": sum(1 for v in vehicles if v.status == "available"),
            "refrigerated_vehicles": sum(1 for v in vehicles if v.is_refrigerated),
            "total_shipments": len(shipments),
            "active_shipments": sum(1 for s in shipments if s.status in ("scheduled", "picked_up", "in_transit", "out_for_delivery")),
            "delivered_shipments": len(delivered),
            "on_time_deliveries": on_time,
            "on_time_rate_pct": on_time_rate,
            "total_cargo_kg": round(sum(float(s.cargo_weight_kg) for s in shipments), 2),
            "total_freight_cost": round(sum(float(s.estimated_cost) for s in shipments), 2),
        }
