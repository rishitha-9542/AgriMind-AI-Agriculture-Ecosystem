"""Phase 6 Unified Notification Center REST API endpoints."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.services.notification_service import NotificationService
from agrimind.services.workflow_automation_service import WorkflowAutomationService

notifications_bp = Blueprint("notifications", __name__)


@notifications_bp.get("")
@permissions_required("notifications:read")
def list_notifications():
    user = get_current_user()
    page = max(1, int(request.args.get("page", 1)))
    per_page = min(100, max(1, int(request.args.get("per_page", 20))))
    filters = {
        "category": request.args.get("category"),
        "severity": request.args.get("severity"),
        "unread_only": request.args.get("unread_only"),
        "farm_id": request.args.get("farm_id"),
    }
    return jsonify({"status": "ok", "data": NotificationService.list_notifications(user, filters, page, per_page)}), 200


@notifications_bp.get("/unread-summary")
@permissions_required("notifications:read")
def unread_summary():
    user = get_current_user()
    return jsonify({"status": "ok", "data": NotificationService.unread_summary(user)}), 200


@notifications_bp.get("/digest")
@permissions_required("notifications:read")
def alert_digest():
    user = get_current_user()
    return jsonify({"status": "ok", "data": NotificationService.get_digest(user)}), 200


@notifications_bp.post("")
@permissions_required("notifications:manage")
def create_notification():
    user = get_current_user()
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": NotificationService.create_notification(user, payload)}), 201


@notifications_bp.post("/sync-alerts")
@permissions_required("notifications:manage")
def sync_alerts():
    user = get_current_user()
    return jsonify({"status": "ok", "data": NotificationService.sync_cross_module_alerts(user)}), 200


@notifications_bp.patch("/<int:notification_id>/read")
@permissions_required("notifications:read")
def mark_read(notification_id: int):
    user = get_current_user()
    return jsonify({"status": "ok", "data": NotificationService.mark_read(user, notification_id)}), 200


@notifications_bp.post("/mark-all-read")
@permissions_required("notifications:read")
def mark_all_read():
    user = get_current_user()
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": NotificationService.mark_all_read(user, category=payload.get("category"))}), 200


@notifications_bp.delete("/<int:notification_id>")
@permissions_required("notifications:read")
def archive_notification(notification_id: int):
    user = get_current_user()
    return jsonify({"status": "ok", "data": NotificationService.archive_notification(user, notification_id)}), 200


@notifications_bp.get("/preferences")
@permissions_required("notifications:read")
def get_preferences():
    user = get_current_user()
    return jsonify({"status": "ok", "data": NotificationService.get_preferences(user)}), 200


@notifications_bp.put("/preferences")
@permissions_required("notifications:read")
def update_preferences():
    user = get_current_user()
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": NotificationService.update_preferences(user, payload)}), 200


@notifications_bp.get("/automation-rules")
@permissions_required("notifications:read")
def list_automation_rules():
    user = get_current_user()
    return jsonify({"status": "ok", "data": {"items": WorkflowAutomationService.list_rules(user)}}), 200


@notifications_bp.post("/automation-rules")
@permissions_required("notifications:manage")
def create_automation_rule():
    user = get_current_user()
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": WorkflowAutomationService.create_rule(user, payload)}), 201


@notifications_bp.patch("/automation-rules/<int:rule_id>")
@permissions_required("notifications:manage")
def update_automation_rule(rule_id: int):
    user = get_current_user()
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": WorkflowAutomationService.update_rule(user, rule_id, payload)}), 200


@notifications_bp.delete("/automation-rules/<int:rule_id>")
@permissions_required("notifications:manage")
def delete_automation_rule(rule_id: int):
    user = get_current_user()
    return jsonify({"status": "ok", "data": WorkflowAutomationService.delete_rule(user, rule_id)}), 200


@notifications_bp.post("/automation-rules/<int:rule_id>/evaluate")
@permissions_required("notifications:manage")
def evaluate_automation_rule(rule_id: int):
    user = get_current_user()
    payload = request.get_json(silent=True) or {}
    dry_run = bool(payload.get("dry_run", False))
    return jsonify({"status": "ok", "data": WorkflowAutomationService.evaluate_rule(user, rule_id, dry_run=dry_run)}), 200


@notifications_bp.post("/automation-rules/evaluate-all")
@permissions_required("notifications:manage")
def evaluate_all_automation_rules():
    user = get_current_user()
    payload = request.get_json(silent=True) or {}
    dry_run = bool(payload.get("dry_run", False))
    return jsonify({"status": "ok", "data": WorkflowAutomationService.evaluate_all_active(user, dry_run=dry_run)}), 200


@notifications_bp.get("/automation-rules/executions")
@permissions_required("notifications:read")
def list_automation_executions():
    user = get_current_user()
    page = max(1, int(request.args.get("page", 1)))
    per_page = min(100, max(1, int(request.args.get("per_page", 20))))
    return jsonify({"status": "ok", "data": WorkflowAutomationService.list_executions(user, page, per_page)}), 200


@notifications_bp.post("/automation-rules/<int:rule_id>/dispatch-webhook")
@permissions_required("notifications:manage")
def dispatch_automation_webhook(rule_id: int):
    user = get_current_user()
    payload = request.get_json(silent=True) or {}
    rec = WorkflowAutomationService.dispatch_signed_webhook(
        user,
        rule_id=rule_id,
        target_url=payload.get("target_url", ""),
        event_context=payload.get("event_context"),
    )
    return jsonify({"status": "ok", "data": rec}), 201


@notifications_bp.get("/automation-webhooks")
@permissions_required("notifications:read")
def list_automation_webhooks():
    user = get_current_user()
    raw_rule = request.args.get("rule_id")
    rule_id = int(raw_rule) if raw_rule and raw_rule.isdigit() else None
    return jsonify({"status": "ok", "data": {"items": WorkflowAutomationService.list_webhook_deliveries(user, rule_id)}}), 200


@notifications_bp.post("/automation-webhooks/verify")
@permissions_required("notifications:read")
def verify_automation_webhook():
    import json
    from flask import current_app

    payload = request.get_json(silent=True) or {}
    secret = str(current_app.config.get("WEBHOOK_SIGNING_SECRET") or current_app.config["SECRET_KEY"])
    raw_body = payload.get("canonical_payload")
    if raw_body is None and isinstance(payload.get("payload"), dict):
        raw_body = json.dumps(payload["payload"], sort_keys=True, separators=(",", ":"))
    res = WorkflowAutomationService.verify_webhook_signature(
        secret=secret,
        canonical_payload=str(raw_body or ""),
        signature_header=str(payload.get("signature_header") or ""),
    )
    return jsonify({"status": "ok", "data": res}), 200
