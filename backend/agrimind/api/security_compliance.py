"""Phase 10 DPDP Data Consent & Scoped API Key Management Blueprint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import auth_required, get_current_user
from agrimind.services.security_compliance_service import SecurityComplianceService

security_compliance_bp = Blueprint("security_compliance", __name__)


@security_compliance_bp.get("/consents")
@auth_required
def list_consents():
    return jsonify({"status": "ok", "data": {"items": SecurityComplianceService.list_consents(get_current_user())}}), 200


@security_compliance_bp.post("/consents")
@auth_required
def create_consent():
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": SecurityComplianceService.record_consent(get_current_user(), payload)}), 201


@security_compliance_bp.post("/consents/<int:consent_id>/revoke")
@auth_required
def revoke_consent(consent_id: int):
    return jsonify({"status": "ok", "data": SecurityComplianceService.revoke_consent(get_current_user(), consent_id)}), 200


@security_compliance_bp.get("/api-keys")
@auth_required
def list_keys():
    return jsonify({"status": "ok", "data": {"items": SecurityComplianceService.list_api_keys(get_current_user())}}), 200


@security_compliance_bp.post("/api-keys")
@auth_required
def issue_key():
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": SecurityComplianceService.issue_api_key(get_current_user(), payload)}), 201


@security_compliance_bp.post("/api-keys/<int:key_id>/revoke")
@auth_required
def revoke_key(key_id: int):
    return jsonify({"status": "ok", "data": SecurityComplianceService.revoke_api_key(get_current_user(), key_id)}), 200
