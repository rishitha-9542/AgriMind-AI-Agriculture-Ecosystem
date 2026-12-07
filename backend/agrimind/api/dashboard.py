"""Role-specific dashboard summary endpoint."""

from flask import Blueprint, jsonify

from agrimind.common.decorators import any_permission_required, get_current_user
from agrimind.services.farm_service import FarmService

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.get("/summary")
@any_permission_required("dashboard:admin", "dashboard:farmer", "dashboard:agronomist", "dashboard:field_officer")
def get_dashboard_summary():
    user = get_current_user()
    summary = FarmService.get_dashboard_summary(user)
    return jsonify({"status": "ok", "data": summary}), 200
