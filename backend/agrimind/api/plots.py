"""Plot management and plot history API endpoints."""

from flask import Blueprint, jsonify, request

from agrimind.common.constants import IRRIGATION_TYPES, OWNERSHIP_TYPES, PLOT_STATUSES, SOIL_TYPES
from agrimind.common.decorators import any_permission_required, auth_required, get_current_user
from agrimind.common.pagination import get_pagination_params
from agrimind.schemas.farm_schemas import PlotUpdateSchema
from agrimind.services.farm_service import FarmService

plots_bp = Blueprint("plots", __name__)
plot_update_schema = PlotUpdateSchema()


@plots_bp.get("/metadata")
@auth_required
def get_plot_metadata():
    return (
        jsonify(
            {
                "status": "ok",
                "data": {
                    "soil_types": list(SOIL_TYPES),
                    "irrigation_types": list(IRRIGATION_TYPES),
                    "plot_statuses": list(PLOT_STATUSES),
                    "ownership_types": list(OWNERSHIP_TYPES),
                },
            }
        ),
        200,
    )


@plots_bp.get("")
@any_permission_required("plots:read_all", "plots:read_own", "plots:read_assigned")
def list_all_plots():
    user = get_current_user()
    page, per_page = get_pagination_params()
    farm_id_raw = request.args.get("farm_id")
    farm_id = int(farm_id_raw) if farm_id_raw and farm_id_raw.isdigit() else None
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


@plots_bp.get("/<int:plot_id>")
@any_permission_required("plots:read_all", "plots:read_own", "plots:read_assigned")
def get_plot(plot_id: int):
    user = get_current_user()
    plot = FarmService.get_plot(user, plot_id)
    return jsonify({"status": "ok", "data": plot}), 200


@plots_bp.put("/<int:plot_id>")
@any_permission_required("plots:manage_all", "plots:manage_own", "plots:manage_assigned", "plots:update_crop")
def update_plot(plot_id: int):
    user = get_current_user()
    payload = plot_update_schema.load(request.get_json(silent=True) or {})
    plot = FarmService.update_plot(user, plot_id, payload)
    return jsonify({"status": "ok", "data": plot}), 200


@plots_bp.delete("/<int:plot_id>")
@any_permission_required("plots:manage_all", "plots:manage_own")
def delete_plot(plot_id: int):
    user = get_current_user()
    FarmService.delete_plot(user, plot_id)
    return jsonify({"status": "ok", "message": "Plot deleted successfully."}), 200
