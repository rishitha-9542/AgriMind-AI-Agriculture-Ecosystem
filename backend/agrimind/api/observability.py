"""Phase 9 Observability, OpenAPI 3.1 & Audit Integrity API Blueprint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import permissions_required
from agrimind.services.observability_service import ObservabilityService

observability_bp = Blueprint("observability", __name__)


@observability_bp.get("/openapi.json")
@permissions_required("audit:read")
def get_openapi_json():
    """Return live OpenAPI 3.1.0 specification covering all registered AgriMind endpoints."""
    return jsonify(ObservabilityService.get_openapi_document()), 200


@observability_bp.get("/query-profile")
@permissions_required("audit:read")
def get_query_profile():
    """Return slow-query and N+1 repetition diagnostics."""
    return jsonify({"status": "ok", "data": ObservabilityService.get_profiler().summarize()}), 200


@observability_bp.get("/audit-merkle")
@permissions_required("audit:read")
def get_audit_merkle():
    """Compute tamper-evident SHA-256 hash chain and Merkle root over recent AuditLog rows."""
    lim_raw = request.args.get("limit", "200")
    lim = int(lim_raw) if lim_raw.isdigit() else 200
    return jsonify({"status": "ok", "data": ObservabilityService.get_audit_merkle_verification(lim)}), 200
