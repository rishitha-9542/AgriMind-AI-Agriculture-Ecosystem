"""Phase 8 Satellite & Drone Remote Sensing API Blueprint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.common.errors import ApiError
from agrimind.common.pagination import get_pagination_params
from agrimind.schemas.remote_sensing_schemas import (
    DroneFlightCreateSchema,
    PlotSpectralIngestSchema,
    SatellitePassCreateSchema,
)
from agrimind.services.remote_sensing_service import RemoteSensingService

remote_sensing_bp = Blueprint("remote_sensing", __name__)
pass_schema = SatellitePassCreateSchema()
ingest_schema = PlotSpectralIngestSchema()
drone_schema = DroneFlightCreateSchema()


def _opt_int(name: str) -> int | None:
    raw = request.args.get(name)
    if raw is None or raw == "":
        return None
    if not raw.isdigit():
        raise ApiError(f"Invalid integer parameter '{name}'.", status_code=400, code="INVALID_PARAMETER")
    return int(raw)


@remote_sensing_bp.get("/passes")
@permissions_required("precision:read")
def list_satellite_passes():
    user = get_current_user()
    page, per_page = get_pagination_params()
    data = RemoteSensingService.list_passes(user, farm_id=_opt_int("farm_id"), page=page, per_page=per_page)
    return jsonify({"status": "ok", "data": data}), 200


@remote_sensing_bp.post("/passes")
@permissions_required("precision:manage")
def create_satellite_pass():
    user = get_current_user()
    payload = pass_schema.load(request.get_json(silent=True) or {})
    return jsonify({"status": "ok", "data": RemoteSensingService.create_pass(user, payload)}), 201


@remote_sensing_bp.get("/indices")
@permissions_required("precision:read")
def list_plot_indices():
    user = get_current_user()
    items = RemoteSensingService.list_plot_indices(user, plot_id=_opt_int("plot_id"), farm_id=_opt_int("farm_id"))
    return jsonify({"status": "ok", "data": {"items": items}}), 200


@remote_sensing_bp.post("/indices/ingest")
@permissions_required("precision:manage")
def ingest_plot_spectral():
    user = get_current_user()
    payload = ingest_schema.load(request.get_json(silent=True) or {})
    return jsonify({"status": "ok", "data": RemoteSensingService.ingest_plot_spectral(user, payload)}), 201


@remote_sensing_bp.get("/plots/<int:plot_id>/phenology")
@permissions_required("precision:read")
def get_plot_phenology(plot_id: int):
    user = get_current_user()
    return jsonify({"status": "ok", "data": RemoteSensingService.get_plot_phenology(user, plot_id)}), 200


@remote_sensing_bp.get("/drone-flights")
@permissions_required("precision:read")
def list_drone_flights():
    user = get_current_user()
    items = RemoteSensingService.list_drone_flights(user, plot_id=_opt_int("plot_id"))
    return jsonify({"status": "ok", "data": {"items": items}}), 200


@remote_sensing_bp.post("/drone-flights")
@permissions_required("precision:manage")
def create_drone_flight():
    user = get_current_user()
    payload = drone_schema.load(request.get_json(silent=True) or {})
    return jsonify({"status": "ok", "data": RemoteSensingService.create_drone_flight(user, payload)}), 201


@remote_sensing_bp.post("/drone-flights/<int:flight_id>/transition")
@permissions_required("precision:manage")
def transition_drone_flight(flight_id: int):
    user = get_current_user()
    body = request.get_json(silent=True) or {}
    rec = RemoteSensingService.transition_drone_flight(user, flight_id, body.get("status", ""))
    return jsonify({"status": "ok", "data": rec}), 200
