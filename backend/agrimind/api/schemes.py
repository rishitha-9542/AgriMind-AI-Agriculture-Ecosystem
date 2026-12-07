"""Government Schemes & Subsidies API Blueprint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.common.errors import ApiError
from agrimind.common.pagination import get_pagination_params
from agrimind.schemas.schemes_schemas import (
    GovernmentSchemeCreateSchema,
    GovernmentSchemeUpdateSchema,
    SchemeApplicationCreateSchema,
    SchemeApplicationReviewSchema,
)
from agrimind.services.schemes_alerts_service import SchemeAlertsService
from agrimind.services.schemes_service import SchemeCatalogService, SchemeEligibilityService

schemes_bp = Blueprint("schemes", __name__)
scheme_create_schema = GovernmentSchemeCreateSchema()
scheme_update_schema = GovernmentSchemeUpdateSchema()
application_create_schema = SchemeApplicationCreateSchema()
application_review_schema = SchemeApplicationReviewSchema()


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


@schemes_bp.get("/<int:scheme_id>/eligibility")
@permissions_required("schemes:read")
def check_scheme_eligibility(scheme_id: int):
    user = get_current_user()
    raw_farm = request.args.get("farm_id")
    if not raw_farm or not raw_farm.isdigit():
        raise ApiError("Valid integer query parameter 'farm_id' is required.", status_code=400, code="INVALID_PARAMETER")
    data = SchemeEligibilityService.check_eligibility(user, scheme_id, int(raw_farm))
    return jsonify({"status": "ok", "data": data}), 200


@schemes_bp.get("/applications")
@permissions_required("schemes:read")
def list_scheme_applications():
    user = get_current_user()
    page, per_page = get_pagination_params()
    raw_farm = request.args.get("farm_id")
    farm_id = int(raw_farm) if raw_farm and raw_farm.isdigit() else None
    data = SchemeEligibilityService.list_applications(
        user, page, per_page, status=request.args.get("status"), farm_id=farm_id
    )
    return jsonify({"status": "ok", "data": data}), 200


@schemes_bp.post("/applications")
@permissions_required("schemes:apply")
def submit_scheme_application():
    user = get_current_user()
    payload = application_create_schema.load(request.get_json(silent=True) or {})
    data = SchemeEligibilityService.submit_application(user, payload)
    return jsonify({"status": "ok", "data": data}), 201


@schemes_bp.post("/applications/<int:app_id>/review")
@permissions_required("schemes:manage")
def review_scheme_application(app_id: int):
    user = get_current_user()
    payload = application_review_schema.load(request.get_json(silent=True) or {})
    data = SchemeEligibilityService.review_application(user, app_id, payload)
    return jsonify({"status": "ok", "data": data}), 200


@schemes_bp.get("/bookmarks")
@permissions_required("schemes:read")
def list_scheme_bookmarks():
    user = get_current_user()
    return jsonify({"status": "ok", "data": SchemeAlertsService.list_bookmarks(user)}), 200


@schemes_bp.post("/<int:scheme_id>/bookmark")
@permissions_required("schemes:read")
def toggle_scheme_bookmark(scheme_id: int):
    user = get_current_user()
    body = request.get_json(silent=True) or {}
    data = SchemeAlertsService.toggle_bookmark(user, scheme_id, reminder_notes=body.get("reminder_notes"))
    return jsonify({"status": "ok", "data": data}), 200


@schemes_bp.get("/deadlines")
@permissions_required("schemes:read")
def upcoming_scheme_deadlines():
    raw_days = request.args.get("within_days", "60")
    within_days = int(raw_days) if raw_days.isdigit() else 60
    data = SchemeAlertsService.get_upcoming_deadlines(within_days=within_days)
    return jsonify({"status": "ok", "data": data}), 200


@schemes_bp.get("/eligibility-matrix")
@permissions_required("schemes:read")
def scheme_eligibility_matrix():
    user = get_current_user()
    raw_farm = request.args.get("farm_id")
    if not raw_farm or not raw_farm.isdigit():
        raise ApiError("Valid integer query parameter 'farm_id' is required.", status_code=400, code="INVALID_PARAMETER")
    data = SchemeAlertsService.get_eligibility_matrix(user, int(raw_farm))
    return jsonify({"status": "ok", "data": data}), 200


@schemes_bp.post("/applications/<int:app_id>/documents")
@permissions_required("schemes:manage")
def verify_application_documents(app_id: int):
    user = get_current_user()
    body = request.get_json(silent=True) or {}
    docs = body.get("documents") or []
    if not isinstance(docs, list) or not docs:
        raise ApiError("Non-empty 'documents' list is required.", status_code=400, code="INVALID_DOCUMENTS")
    data = SchemeAlertsService.verify_application_documents(user, app_id, docs)
    return jsonify({"status": "ok", "data": data}), 201
