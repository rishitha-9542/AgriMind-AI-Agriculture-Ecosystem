"""Phase 6 Precision Agriculture Geospatial Zones & VRA Prescription API Blueprint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.common.errors import ApiError
from agrimind.schemas.precision_ag_schemas import GeoZoneCreateSchema, VariableRatePrescriptionCreateSchema
from agrimind.schemas.field_scouting_schemas import (
    ScoutingMissionCreateSchema,
    ScoutingObservationCreateSchema,
)
from agrimind.services.field_scouting_service import FieldScoutingService
from agrimind.services.precision_ag_service import PrecisionAgService

precision_bp = Blueprint("precision", __name__)
zone_create_schema = GeoZoneCreateSchema()
vra_create_schema = VariableRatePrescriptionCreateSchema()
scout_mission_schema = ScoutingMissionCreateSchema()
scout_obs_schema = ScoutingObservationCreateSchema()


def _parse_int_arg(name: str) -> int | None:
    raw = request.args.get(name)
    if raw is None or raw == "":
        return None
    if not raw.isdigit():
        raise ApiError(f"Invalid integer value for '{name}'.", status_code=400, code="INVALID_PARAMETER")
    return int(raw)


@precision_bp.get("/zones")
@permissions_required("precision:read")
def list_geo_zones():
    user = get_current_user()
    items = PrecisionAgService.list_zones(
        user, farm_id=_parse_int_arg("farm_id"), plot_id=_parse_int_arg("plot_id")
    )
    return jsonify({"status": "ok", "data": {"items": items}}), 200


@precision_bp.post("/zones")
@permissions_required("precision:manage")
def create_geo_zone():
    user = get_current_user()
    payload = zone_create_schema.load(request.get_json(silent=True) or {})
    record = PrecisionAgService.create_zone(user, payload)
    return jsonify({"status": "ok", "data": record}), 201


@precision_bp.delete("/zones/<int:zone_id>")
@permissions_required("precision:manage")
def delete_geo_zone(zone_id: int):
    user = get_current_user()
    PrecisionAgService.delete_zone(user, zone_id)
    return jsonify({"status": "ok", "data": {"deleted": True, "id": zone_id}}), 200


@precision_bp.get("/prescriptions")
@permissions_required("precision:read")
def list_prescriptions():
    user = get_current_user()
    items = PrecisionAgService.list_prescriptions(
        user, farm_id=_parse_int_arg("farm_id"), plot_id=_parse_int_arg("plot_id")
    )
    return jsonify({"status": "ok", "data": {"items": items}}), 200


@precision_bp.post("/prescriptions")
@permissions_required("precision:manage")
def create_prescription():
    user = get_current_user()
    payload = vra_create_schema.load(request.get_json(silent=True) or {})
    record = PrecisionAgService.create_prescription(user, payload)
    return jsonify({"status": "ok", "data": record}), 201


@precision_bp.post("/plots/<int:plot_id>/vra/generate")
@permissions_required("precision:manage")
def generate_plot_vra(plot_id: int):
    user = get_current_user()
    data = PrecisionAgService.generate_plot_vra_prescriptions(user, plot_id)
    return jsonify({"status": "ok", "data": data}), 201


@precision_bp.post("/prescriptions/<int:rx_id>/transition")
@permissions_required("precision:manage")
def transition_prescription(rx_id: int):
    user = get_current_user()
    body = request.get_json(silent=True) or {}
    record = PrecisionAgService.transition_prescription(user, rx_id, body.get("status", ""))
    return jsonify({"status": "ok", "data": record}), 200


@precision_bp.get("/plots/<int:plot_id>/geojson")
@permissions_required("precision:read")
def export_plot_geojson(plot_id: int):
    user = get_current_user()
    fc = PrecisionAgService.export_plot_geojson(user, plot_id)
    return jsonify({"status": "ok", "data": fc}), 200


@precision_bp.get("/scouting/missions")
@permissions_required("precision:read")
def list_scouting_missions():
    user = get_current_user()
    items = FieldScoutingService.list_missions(
        user,
        farm_id=_parse_int_arg("farm_id"),
        plot_id=_parse_int_arg("plot_id"),
        status=request.args.get("status"),
    )
    return jsonify({"status": "ok", "data": {"items": items}}), 200


@precision_bp.post("/scouting/missions")
@permissions_required("precision:manage")
def create_scouting_mission():
    user = get_current_user()
    payload = scout_mission_schema.load(request.get_json(silent=True) or {})
    record = FieldScoutingService.create_mission(user, payload)
    return jsonify({"status": "ok", "data": record}), 201


@precision_bp.post("/scouting/missions/<int:mission_id>/observations")
@permissions_required("precision:manage")
def add_scouting_observation(mission_id: int):
    user = get_current_user()
    payload = scout_obs_schema.load(request.get_json(silent=True) or {})
    record = FieldScoutingService.add_observation(user, mission_id, payload)
    return jsonify({"status": "ok", "data": record}), 201


@precision_bp.post("/scouting/missions/<int:mission_id>/submit")
@permissions_required("precision:manage")
def submit_scouting_mission(mission_id: int):
    user = get_current_user()
    body = request.get_json(silent=True) or {}
    record = FieldScoutingService.submit_mission(user, mission_id, findings_summary=body.get("findings_summary"))
    return jsonify({"status": "ok", "data": record}), 200


@precision_bp.post("/scouting/missions/<int:mission_id>/signoff")
@permissions_required("precision:manage")
def signoff_scouting_mission(mission_id: int):
    user = get_current_user()
    body = request.get_json(silent=True) or {}
    record = FieldScoutingService.signoff_mission(user, mission_id, findings_summary=body.get("findings_summary"))
    return jsonify({"status": "ok", "data": record}), 200


@precision_bp.get("/scouting/analytics")
@permissions_required("precision:read")
def get_scouting_analytics():
    user = get_current_user()
    data = FieldScoutingService.get_scouting_analytics(user, farm_id=_parse_int_arg("farm_id"))
    return jsonify({"status": "ok", "data": data}), 200


@precision_bp.post("/prescriptions/<int:rx_id>/applications")
@permissions_required("precision:manage")
def log_vra_application(rx_id: int):
    user = get_current_user()
    body = request.get_json(silent=True) or {}
    rec = PrecisionAgService.log_vra_application(user, rx_id, body)
    return jsonify({"status": "ok", "data": rec}), 201


@precision_bp.get("/applications")
@permissions_required("precision:read")
def list_vra_applications():
    user = get_current_user()
    items = PrecisionAgService.list_vra_applications(user, plot_id=_parse_int_arg("plot_id"))
    return jsonify({"status": "ok", "data": {"items": items}}), 200
