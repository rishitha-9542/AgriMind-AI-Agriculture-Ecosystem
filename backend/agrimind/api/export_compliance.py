"""Phase 9 Biosecurity, MRL & Export Phytosanitary API Blueprint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.services.export_compliance_service import ExportComplianceService

export_compliance_bp = Blueprint("export_compliance", __name__)


@export_compliance_bp.get("/phi-rules")
@permissions_required("quality:read")
def list_phi():
    return jsonify({"status": "ok", "data": {"items": ExportComplianceService.list_phi_rules(get_current_user())}}), 200


@export_compliance_bp.post("/phi-rules")
@permissions_required("quality:manage")
def create_phi():
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": ExportComplianceService.record_phi_spray(get_current_user(), payload)}), 201


@export_compliance_bp.get("/mrl-tests")
@permissions_required("quality:read")
def list_mrl():
    return jsonify({"status": "ok", "data": {"items": ExportComplianceService.list_mrl_tests(get_current_user())}}), 200


@export_compliance_bp.post("/mrl-tests")
@permissions_required("quality:manage")
def submit_mrl():
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": ExportComplianceService.submit_mrl_test(get_current_user(), payload)}), 201


@export_compliance_bp.get("/certificates")
@permissions_required("quality:read")
def list_certs():
    return jsonify({"status": "ok", "data": {"items": ExportComplianceService.list_certificates(get_current_user())}}), 200


@export_compliance_bp.post("/certificates")
@permissions_required("quality:manage")
def issue_cert():
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": ExportComplianceService.issue_phytosanitary_cert(get_current_user(), payload)}), 201


@export_compliance_bp.post("/certificates/<int:cert_id>/inspect")
@permissions_required("quality:manage")
def inspect_lot(cert_id: int):
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": ExportComplianceService.record_port_inspection(get_current_user(), cert_id, payload)}), 201
