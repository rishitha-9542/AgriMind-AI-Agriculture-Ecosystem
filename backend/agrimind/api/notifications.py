"""Phase 6 Unified Notification Center REST API endpoints."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.services.notification_service import NotificationService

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
