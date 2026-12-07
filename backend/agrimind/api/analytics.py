"""Cross-module Advanced Analytics & Reporting API Blueprint."""

from flask import Blueprint, Response, jsonify

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.services.analytics_service import AnalyticsService

analytics_bp = Blueprint("analytics", __name__)


@analytics_bp.get("/overview")
@permissions_required("analytics:read")
def analytics_overview():
    user = get_current_user()
    data = AnalyticsService.get_overview(user)
    return jsonify({"status": "ok", "data": data}), 200


@analytics_bp.get("/farm-performance")
@permissions_required("analytics:read")
def farm_performance():
    user = get_current_user()
    data = AnalyticsService.get_farm_performance(user)
    return jsonify({"status": "ok", "data": data}), 200


@analytics_bp.get("/export.csv")
@permissions_required("analytics:read")
def export_overview_csv():
    user = get_current_user()
    csv_body = AnalyticsService.export_overview_csv(user)
    return Response(
        csv_body,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=agrimind_farm_performance.csv"},
    )


@analytics_bp.get("/trends")
@permissions_required("analytics:read")
def analytics_trends():
    user = get_current_user()
    return jsonify({"status": "ok", "data": AnalyticsService.get_monthly_trends(user)}), 200


@analytics_bp.get("/benchmarks")
@permissions_required("analytics:read")
def analytics_benchmarks():
    user = get_current_user()
    return jsonify({"status": "ok", "data": AnalyticsService.get_benchmarks(user)}), 200
