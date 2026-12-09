"""Phase 8 Dairy, Livestock & Integrated Mixed-Farming API Blueprint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.common.errors import ApiError
from agrimind.schemas.livestock_schemas import (
    HerdCreateSchema,
    MilkYieldCreateSchema,
    RationComputeSchema,
    VetEventCreateSchema,
)
from agrimind.services.livestock_service import LivestockService

livestock_bp = Blueprint("livestock", __name__)
herd_schema = HerdCreateSchema()
milk_schema = MilkYieldCreateSchema()
vet_schema = VetEventCreateSchema()
ration_schema = RationComputeSchema()


def _opt_int(name: str) -> int | None:
    raw = request.args.get(name)
    if raw is None or raw == "":
        return None
    if not raw.isdigit():
        raise ApiError(f"Invalid integer parameter '{name}'.", status_code=400, code="INVALID_PARAMETER")
    return int(raw)


@livestock_bp.get("/herds")
@permissions_required("operations:read")
def list_herds():
    user = get_current_user()
    return jsonify({"status": "ok", "data": {"items": LivestockService.list_herds(user, farm_id=_opt_int("farm_id"))}}), 200


@livestock_bp.post("/herds")
@permissions_required("operations:manage")
def create_herd():
    user = get_current_user()
    payload = herd_schema.load(request.get_json(silent=True) or {})
    return jsonify({"status": "ok", "data": LivestockService.create_herd(user, payload)}), 201


@livestock_bp.get("/milk-logs")
@permissions_required("operations:read")
def list_milk_logs():
    user = get_current_user()
    return jsonify({"status": "ok", "data": {"items": LivestockService.list_milk_logs(user, herd_id=_opt_int("herd_id"))}}), 200


@livestock_bp.post("/milk-logs")
@permissions_required("operations:manage")
def create_milk_log():
    user = get_current_user()
    payload = milk_schema.load(request.get_json(silent=True) or {})
    return jsonify({"status": "ok", "data": LivestockService.log_milk_yield(user, payload)}), 201


@livestock_bp.get("/vet-events")
@permissions_required("operations:read")
def list_vet_events():
    user = get_current_user()
    return jsonify({"status": "ok", "data": {"items": LivestockService.list_vet_events(user, herd_id=_opt_int("herd_id"))}}), 200


@livestock_bp.post("/vet-events")
@permissions_required("operations:manage")
def create_vet_event():
    user = get_current_user()
    payload = vet_schema.load(request.get_json(silent=True) or {})
    return jsonify({"status": "ok", "data": LivestockService.log_vet_event(user, payload)}), 201


@livestock_bp.get("/rations")
@permissions_required("operations:read")
def list_rations():
    user = get_current_user()
    return jsonify({"status": "ok", "data": {"items": LivestockService.list_rations(user, herd_id=_opt_int("herd_id"))}}), 200


@livestock_bp.post("/rations")
@permissions_required("operations:manage")
def create_ration():
    user = get_current_user()
    payload = ration_schema.load(request.get_json(silent=True) or {})
    return jsonify({"status": "ok", "data": LivestockService.compute_and_save_ration(user, payload)}), 201
