"""AI Model Registry & Prediction API Blueprint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import auth_required, get_current_user, permissions_required
from agrimind.services.ai_registry_service import AIModelRegistryService

ai_bp = Blueprint("ai", __name__)


@ai_bp.get("/models/status")
@auth_required
def get_models_status():
    status = AIModelRegistryService.get_status()
    return jsonify({"status": "ok", "data": status}), 200


@ai_bp.get("/models")
@permissions_required("ai:models_manage")
def list_registered_models():
    task_type = request.args.get("task_type")
    models = AIModelRegistryService.list_models(task_type=task_type)
    return jsonify({"status": "ok", "data": models}), 200


@ai_bp.post("/models/sync")
@permissions_required("ai:models_manage")
def sync_local_models():
    actor = get_current_user()
    result = AIModelRegistryService.sync_local_models(actor)
    return jsonify({"status": "ok", "data": result}), 200


@ai_bp.patch("/models/<int:model_id>/activate")
@permissions_required("ai:models_manage")
def activate_model(model_id: int):
    actor = get_current_user()
    model = AIModelRegistryService.activate_model(actor, model_id)
    return jsonify({"status": "ok", "data": model}), 200
