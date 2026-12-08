"""Phase 6 Enterprise Reporting, Compliance Snapshots & Tenant Quota API Blueprint."""

from flask import Blueprint, Response, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.services.enterprise_governance_service import EnterpriseGovernanceService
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


@enterprise_ops_bp.post("/quotas/meter")
@permissions_required("reports:manage")
def capture_quota_usage_snapshot():
    user = get_current_user()
    return jsonify({"status": "ok", "data": EnterpriseOpsService.capture_usage_snapshot(user)}), 201


@enterprise_ops_bp.get("/quotas/usage-snapshots")
@permissions_required("reports:read")
def list_quota_usage_snapshots():
    raw_limit = request.args.get("limit")
    limit = int(raw_limit) if raw_limit and raw_limit.isdigit() else 20
    return jsonify({"status": "ok", "data": {"items": EnterpriseOpsService.list_usage_snapshots(limit=limit)}}), 200


@enterprise_ops_bp.post("/governance/diagnostics")
@permissions_required("reports:manage")
def run_governance_diagnostics():
    user = get_current_user()
    payload = request.get_json(silent=True) or {}
    scope = str(payload.get("scope") or "platform")
    auto_open = bool(payload.get("auto_open_incidents", True))
    return (
        jsonify(
            {
                "status": "ok",
                "data": EnterpriseGovernanceService.run_diagnostics(user, scope=scope, auto_open_incidents=auto_open),
            }
        ),
        201,
    )


@enterprise_ops_bp.get("/governance/diagnostics")
@permissions_required("reports:read")
def list_governance_diagnostics():
    page = max(1, int(request.args.get("page", 1)))
    per_page = min(100, max(1, int(request.args.get("per_page", 20))))
    return jsonify({"status": "ok", "data": EnterpriseGovernanceService.list_runs(page, per_page)}), 200


@enterprise_ops_bp.get("/governance/incidents")
@permissions_required("reports:read")
def list_sla_incidents():
    page = max(1, int(request.args.get("page", 1)))
    per_page = min(100, max(1, int(request.args.get("per_page", 20))))
    return (
        jsonify(
            {
                "status": "ok",
                "data": EnterpriseGovernanceService.list_incidents(
                    status=request.args.get("status"),
                    severity=request.args.get("severity"),
                    page=page,
                    per_page=per_page,
                ),
            }
        ),
        200,
    )


@enterprise_ops_bp.patch("/governance/incidents/<int:incident_id>")
@permissions_required("reports:manage")
def update_sla_incident(incident_id: int):
    user = get_current_user()
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": EnterpriseGovernanceService.update_incident(user, incident_id, payload)}), 200


@enterprise_ops_bp.get("/governance/compliance-bundle")
@permissions_required("reports:read")
def get_compliance_bundle():
    return jsonify({"status": "ok", "data": EnterpriseGovernanceService.compliance_bundle()}), 200


@enterprise_ops_bp.get("/governance/unified-bundle")
@permissions_required("reports:read")
def get_unified_compliance_bundle():
    user = get_current_user()
    return jsonify({"status": "ok", "data": EnterpriseGovernanceService.unified_compliance_export(user)}), 200


@enterprise_ops_bp.get("/governance/unified-bundle.csv")
@permissions_required("reports:read")
def export_unified_compliance_csv():
    user = get_current_user()
    filename, csv_content = EnterpriseGovernanceService.export_compliance_bundle_csv(user)
    return Response(
        csv_content,
        status=200,
        mimetype="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
