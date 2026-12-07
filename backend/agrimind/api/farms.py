"""Farm management API endpoints."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import any_permission_required, get_current_user, permissions_required
from agrimind.common.pagination import get_pagination_params
from agrimind.schemas.farm_schemas import FarmCreateSchema, FarmStatusSchema, FarmUpdateSchema, PlotCreateSchema
from agrimind.services.farm_service import FarmService

farms_bp = Blueprint("farms", __name__)

farm_create_schema = FarmCreateSchema()
farm_update_schema = FarmUpdateSchema()
farm_status_schema = FarmStatusSchema()
plot_create_schema = PlotCreateSchema()


def _parse_bool_arg(name: str):
    raw = request.args.get(name)
    if raw is None or raw == "":
        return None
    return raw.lower() in ("1", "true", "yes")


@farms_bp.get("/field-officers")
@permissions_required("farms:manage_all")
def list_field_officers():
    officers = FarmService.list_field_officers()
    return jsonify({"status": "ok", "data": officers}), 200


@farms_bp.get("")
@any_permission_required("farms:read_all", "farms:read_own", "farms:read_assigned")
def list_farms():
    user = get_current_user()
    page, per_page = get_pagination_params()
    data = FarmService.list_farms(
        user=user,
        page=page,
        per_page=per_page,
        search=request.args.get("search"),
        state=request.args.get("state"),
        district=request.args.get("district"),
        ownership_type=request.args.get("ownership_type"),
        is_active=_parse_bool_arg("is_active"),
        assigned_to_me=_parse_bool_arg("assigned_to_me") or False,
    )
    return jsonify({"status": "ok", "data": data}), 200


@farms_bp.post("")
@any_permission_required("farms:manage_all", "farms:manage_own")
def create_farm():
    user = get_current_user()
    payload = farm_create_schema.load(request.get_json(silent=True) or {})
    farm = FarmService.create_farm(user, payload)
    return jsonify({"status": "ok", "data": farm}), 201


@farms_bp.get("/<int:farm_id>")
@any_permission_required("farms:read_all", "farms:read_own", "farms:read_assigned")
def get_farm(farm_id: int):
    user = get_current_user()
    farm = FarmService.get_farm(user, farm_id, include_plots=True)
    return jsonify({"status": "ok", "data": farm}), 200


@farms_bp.put("/<int:farm_id>")
@any_permission_required("farms:manage_all", "farms:manage_own", "farms:manage_assigned")
def update_farm(farm_id: int):
    user = get_current_user()
    payload = farm_update_schema.load(request.get_json(silent=True) or {})
    farm = FarmService.update_farm(user, farm_id, payload)
    return jsonify({"status": "ok", "data": farm}), 200


@farms_bp.patch("/<int:farm_id>/status")
@any_permission_required("farms:manage_all", "farms:manage_own", "farms:manage_assigned")
def toggle_farm_status(farm_id: int):
    user = get_current_user()
    payload = farm_status_schema.load(request.get_json(silent=True) or {})
    farm = FarmService.update_farm(user, farm_id, {"is_active": payload["is_active"]})
    return jsonify({"status": "ok", "data": farm}), 200


@farms_bp.get("/<int:farm_id>/plots")
@any_permission_required("plots:read_all", "plots:read_own", "plots:read_assigned")
def list_farm_plots(farm_id: int):
    user = get_current_user()
    page, per_page = get_pagination_params()
    data = FarmService.list_plots(
        user=user,
        page=page,
        per_page=per_page,
        farm_id=farm_id,
        status=request.args.get("status"),
        soil_type=request.args.get("soil_type"),
        irrigation_type=request.args.get("irrigation_type"),
        search=request.args.get("search"),
    )
    return jsonify({"status": "ok", "data": data}), 200


@farms_bp.post("/<int:farm_id>/plots")
@any_permission_required("plots:manage_all", "plots:manage_own", "plots:manage_assigned")
def create_farm_plot(farm_id: int):
    user = get_current_user()
    payload = plot_create_schema.load(request.get_json(silent=True) or {})
    plot = FarmService.create_plot(user, farm_id, payload)
    return jsonify({"status": "ok", "data": plot}), 201
