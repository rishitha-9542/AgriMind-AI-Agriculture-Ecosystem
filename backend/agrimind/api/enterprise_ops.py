"""Phase 6 Enterprise Reporting, Compliance Snapshots & Tenant Quota API Blueprint."""

from flask import Blueprint, Response, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.services.enterprise_ops_service import EnterpriseOpsService

enterprise_ops_bp = Blueprint("enterprise_ops", __name__)


@enterprise_ops_bp.get("/definitions")
@permissions_required("reports:read")
def list_definitions():
    return jsonify({"status": "ok", "data": {"items": EnterpriseOpsService.list_definitions()}}), 200


@enterprise_ops_bp.post("/definitions")
@permissions_required("reports:manage")
def create_definition():
    user = get_current_user()
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": EnterpriseOpsService.create_definition(user, payload)}), 201


@enterprise_ops_bp.delete("/definitions/<int:definition_id>")
@permissions_required("reports:manage")
def delete_definition(definition_id: int):
    user = get_current_user()
    return jsonify({"status": "ok", "data": EnterpriseOpsService.delete_definition(user, definition_id)}), 200


@enterprise_ops_bp.post("/run")
@permissions_required("reports:manage")
def run_report():
    user = get_current_user()
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": EnterpriseOpsService.run_report(user, payload)}), 201


@enterprise_ops_bp.get("/runs")
@permissions_required("reports:read")
def list_runs():
    page = max(1, int(request.args.get("page", 1)))
    per_page = min(100, max(1, int(request.args.get("per_page", 20))))
    domain = request.args.get("report_domain")
    return jsonify({"status": "ok", "data": EnterpriseOpsService.list_runs(page, per_page, domain=domain)}), 200


@enterprise_ops_bp.get("/runs/<int:run_id>/export")
@permissions_required("reports:read")
def export_run_csv(run_id: int):
    filename, csv_content = EnterpriseOpsService.export_run_csv(run_id)
    return Response(
        csv_content,
        status=200,
        mimetype="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@enterprise_ops_bp.get("/quotas")
@permissions_required("reports:read")
def get_quotas():
    return jsonify({"status": "ok", "data": EnterpriseOpsService.get_quota_status()}), 200


@enterprise_ops_bp.put("/quotas")
@permissions_required("reports:manage")
def update_quotas():
    user = get_current_user()
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": EnterpriseOpsService.update_quota(user, payload)}), 200
