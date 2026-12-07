"""Soil Testing API Blueprint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.common.errors import ApiError
from agrimind.common.pagination import get_pagination_params
from agrimind.schemas.soil_schemas import SoilTestCreateSchema, SoilTestUpdateSchema
from agrimind.services.soil_service import SoilTestService

soil_bp = Blueprint("soil", __name__)
soil_create_schema = SoilTestCreateSchema()
soil_update_schema = SoilTestUpdateSchema()


def _parse_int_arg(name: str) -> int | None:
    raw = request.args.get(name)
    if raw is None or raw == "":
        return None
    if not raw.isdigit():
        raise ApiError(f"Invalid integer value for '{name}'.", status_code=400, code="INVALID_PARAMETER")
    return int(raw)


@soil_bp.get("/tests")
@permissions_required("soil:read")
def list_soil_tests():
    user = get_current_user()
    page, per_page = get_pagination_params()
    data = SoilTestService.list_tests(
        user=user,
        page=page,
        per_page=per_page,
        farm_id=_parse_int_arg("farm_id"),
        plot_id=_parse_int_arg("plot_id"),
        health_rating=request.args.get("health_rating"),
        testing_method=request.args.get("testing_method"),
        search=request.args.get("search"),
    )
    return jsonify({"status": "ok", "data": data}), 200


@soil_bp.post("/tests")
@permissions_required("soil:manage")
def create_soil_test():
    user = get_current_user()
    payload = soil_create_schema.load(request.get_json(silent=True) or {})
    record = SoilTestService.create_test(user, payload)
    return jsonify({"status": "ok", "data": record}), 201


@soil_bp.get("/tests/<int:test_id>")
@permissions_required("soil:read")
def get_soil_test(test_id: int):
    user = get_current_user()
    record = SoilTestService.get_test(user, test_id)
    return jsonify({"status": "ok", "data": record}), 200


@soil_bp.put("/tests/<int:test_id>")
@permissions_required("soil:manage")
def update_soil_test(test_id: int):
    user = get_current_user()
    payload = soil_update_schema.load(request.get_json(silent=True) or {})
    record = SoilTestService.update_test(user, test_id, payload)
    return jsonify({"status": "ok", "data": record}), 200


@soil_bp.delete("/tests/<int:test_id>")
@permissions_required("soil:manage")
def delete_soil_test(test_id: int):
    user = get_current_user()
    SoilTestService.delete_test(user, test_id)
    return jsonify({"status": "ok", "message": "Soil test deleted successfully."}), 200
