"""Agricultural Logistics API Blueprint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.common.pagination import get_pagination_params
from agrimind.schemas.logistics_schemas import (
    CheckpointCreateSchema,
    ShipmentCreateSchema,
    VehicleCreateSchema,
    VehicleUpdateSchema,
)
from agrimind.services.logistics_service import LogisticsService

logistics_bp = Blueprint("logistics", __name__)
vehicle_create_schema = VehicleCreateSchema()
vehicle_update_schema = VehicleUpdateSchema()
shipment_create_schema = ShipmentCreateSchema()
checkpoint_create_schema = CheckpointCreateSchema()


@logistics_bp.get("/vehicles")
@permissions_required("logistics:read")
def list_vehicles():
    page, per_page = get_pagination_params()
    refrigerated_only = request.args.get("refrigerated_only", "").lower() in ("1", "true", "yes")
    data = LogisticsService.list_vehicles(
        page=page,
        per_page=per_page,
        status=request.args.get("status"),
        refrigerated_only=refrigerated_only,
    )
    return jsonify({"status": "ok", "data": data}), 200


@logistics_bp.post("/vehicles")
@permissions_required("logistics:manage")
def create_vehicle():
    user = get_current_user()
    payload = vehicle_create_schema.load(request.get_json(silent=True) or {})
    data = LogisticsService.create_vehicle(user, payload)
    return jsonify({"status": "ok", "data": data}), 201


@logistics_bp.patch("/vehicles/<int:vehicle_id>")
@permissions_required("logistics:manage")
def update_vehicle(vehicle_id: int):
    user = get_current_user()
    payload = vehicle_update_schema.load(request.get_json(silent=True) or {})
    data = LogisticsService.update_vehicle(user, vehicle_id, payload)
    return jsonify({"status": "ok", "data": data}), 200


@logistics_bp.get("/shipments")
@permissions_required("logistics:read")
def list_shipments():
    user = get_current_user()
    page, per_page = get_pagination_params()
    data = LogisticsService.list_shipments(user, page=page, per_page=per_page, status=request.args.get("status"))
    return jsonify({"status": "ok", "data": data}), 200


@logistics_bp.post("/shipments")
@permissions_required("logistics:manage")
def create_shipment():
    user = get_current_user()
    payload = shipment_create_schema.load(request.get_json(silent=True) or {})
    data = LogisticsService.create_shipment(user, payload)
    return jsonify({"status": "ok", "data": data}), 201


@logistics_bp.get("/shipments/<int:shipment_id>")
@permissions_required("logistics:read")
def get_shipment(shipment_id: int):
    user = get_current_user()
    data = LogisticsService.get_shipment(user, shipment_id)
    return jsonify({"status": "ok", "data": data}), 200


@logistics_bp.post("/shipments/<int:shipment_id>/checkpoints")
@permissions_required("logistics:manage")
def add_checkpoint(shipment_id: int):
    user = get_current_user()
    payload = checkpoint_create_schema.load(request.get_json(silent=True) or {})
    data = LogisticsService.add_checkpoint(user, shipment_id, payload)
    return jsonify({"status": "ok", "data": data}), 201


@logistics_bp.get("/analytics")
@permissions_required("logistics:read")
def analytics():
    user = get_current_user()
    data = LogisticsService.analytics(user)
    return jsonify({"status": "ok", "data": data}), 200


@logistics_bp.get("/alerts")
@permissions_required("logistics:read")
def list_cold_alerts():
    user = get_current_user()
    return jsonify({"status": "ok", "data": LogisticsService.list_cold_alerts(user)}), 200


@logistics_bp.post("/alerts/<int:alert_id>/acknowledge")
@permissions_required("logistics:manage")
def acknowledge_cold_alert(alert_id: int):
    user = get_current_user()
    body = request.get_json(silent=True) or {}
    data = LogisticsService.acknowledge_cold_alert(user, alert_id, notes=body.get("resolution_notes"))
    return jsonify({"status": "ok", "data": data}), 200


@logistics_bp.get("/estimate")
@permissions_required("logistics:read")
def estimate_freight_quote():
    distance_km = float(request.args.get("distance_km", 50))
    cargo_weight_kg = float(request.args.get("cargo_weight_kg", 500))
    cold = request.args.get("requires_cold_chain", "").lower() in ("1", "true", "yes")
    data = LogisticsService.estimate_route_quote(distance_km, cargo_weight_kg, requires_cold_chain=cold)
    return jsonify({"status": "ok", "data": data}), 200
