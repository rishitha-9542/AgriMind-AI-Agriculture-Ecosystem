"""Phase 9 Agronomic Field Trials & ANOVA API Blueprint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.services.field_trials_service import FieldTrialsService

trials_bp = Blueprint("trials", __name__)


@trials_bp.get("/")
@permissions_required("ai:history_read")
def list_trials():
    return jsonify({"status": "ok", "data": {"items": FieldTrialsService.list_trials(get_current_user())}}), 200


@trials_bp.post("/")
@permissions_required("ai:predict")
def create_trial():
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": FieldTrialsService.create_trial(get_current_user(), payload)}), 201


@trials_bp.post("/<int:trial_id>/observations")
@permissions_required("ai:predict")
def add_observations(trial_id: int):
    payload = request.get_json(silent=True) or {}
    items = FieldTrialsService.add_observations(get_current_user(), trial_id, payload.get("observations") or [])
    return jsonify({"status": "ok", "data": {"items": items}}), 201


@trials_bp.post("/<int:trial_id>/anova")
@permissions_required("ai:predict")
def run_anova(trial_id: int):
    return jsonify({"status": "ok", "data": FieldTrialsService.run_anova(get_current_user(), trial_id)}), 200
