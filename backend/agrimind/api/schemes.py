"""Government Schemes & Subsidies API Blueprint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.common.pagination import get_pagination_params
from agrimind.schemas.schemes_schemas import GovernmentSchemeCreateSchema, GovernmentSchemeUpdateSchema
from agrimind.services.schemes_service import SchemeCatalogService

schemes_bp = Blueprint("schemes", __name__)
scheme_create_schema = GovernmentSchemeCreateSchema()
scheme_update_schema = GovernmentSchemeUpdateSchema()


@schemes_bp.get("")
@permissions_required("schemes:read")
def list_schemes():
    page, per_page = get_pagination_params()
    active_only = request.args.get("active_only", "true").lower() not in ("0", "false", "no")
    data = SchemeCatalogService.list_schemes(
        page=page,
        per_page=per_page,
        category=request.args.get("category"),
        state_scope=request.args.get("state_scope"),
        active_only=active_only,
        search=request.args.get("search"),
    )
    return jsonify({"status": "ok", "data": data}), 200


@schemes_bp.post("")
@permissions_required("schemes:manage")
def create_scheme():
    user = get_current_user()
    payload = scheme_create_schema.load(request.get_json(silent=True) or {})
    record = SchemeCatalogService.create_scheme(user, payload)
    return jsonify({"status": "ok", "data": record}), 201


@schemes_bp.post("/seed-defaults")
@permissions_required("schemes:manage")
def seed_default_schemes():
    user = get_current_user()
    created = SchemeCatalogService.seed_defaults(user)
    return jsonify({"status": "ok", "data": {"seeded_count": len(created), "items": created}}), 201


@schemes_bp.get("/<int:scheme_id>")
@permissions_required("schemes:read")
def get_scheme(scheme_id: int):
    record = SchemeCatalogService.get_scheme(scheme_id)
    return jsonify({"status": "ok", "data": record}), 200


@schemes_bp.put("/<int:scheme_id>")
@permissions_required("schemes:manage")
def update_scheme(scheme_id: int):
    user = get_current_user()
    payload = scheme_update_schema.load(request.get_json(silent=True) or {})
    record = SchemeCatalogService.update_scheme(user, scheme_id, payload)
    return jsonify({"status": "ok", "data": record}), 200


@schemes_bp.delete("/<int:scheme_id>")
@permissions_required("schemes:manage")
def delete_scheme(scheme_id: int):
    user = get_current_user()
    SchemeCatalogService.delete_scheme(user, scheme_id)
    return jsonify({"status": "ok", "message": "Government scheme deleted successfully."}), 200
