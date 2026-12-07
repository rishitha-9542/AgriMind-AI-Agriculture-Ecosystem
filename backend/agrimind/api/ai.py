"""AI Model Registry & Prediction API Blueprint."""

from pathlib import Path

from flask import Blueprint, current_app, jsonify, request, send_from_directory
from werkzeug.utils import secure_filename

from agrimind.common.decorators import auth_required, get_current_user, permissions_required
from agrimind.common.errors import ApiError
from agrimind.common.pagination import get_pagination_params
from agrimind.schemas.ai_schemas import CropRecommendSchema
from agrimind.services.ai_prediction_service import AIPredictionService
from agrimind.services.ai_registry_service import AIModelRegistryService

ai_bp = Blueprint("ai", __name__)
crop_recommend_schema = CropRecommendSchema()


def _parse_int_arg(name: str) -> int | None:
    raw = request.args.get(name) or request.form.get(name)
    if raw is None or raw == "":
        return None
    if not str(raw).isdigit():
        raise ApiError(f"Invalid integer value for '{name}'.", status_code=400, code="INVALID_PARAMETER")
    return int(raw)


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


@ai_bp.post("/crop-recommend")
@permissions_required("ai:predict")
def recommend_crop():
    user = get_current_user()
    payload = crop_recommend_schema.load(request.get_json(silent=True) or {})
    record = AIPredictionService.recommend_crop(user, payload)
    return jsonify({"status": "ok", "data": record}), 201


@ai_bp.get("/crop-recommendations")
@permissions_required("ai:history_read")
def list_crop_recommendations():
    user = get_current_user()
    page, per_page = get_pagination_params()
    data = AIPredictionService.list_crop_recommendations(
        user=user,
        page=page,
        per_page=per_page,
        farm_id=_parse_int_arg("farm_id"),
        plot_id=_parse_int_arg("plot_id"),
    )
    return jsonify({"status": "ok", "data": data}), 200


@ai_bp.post("/disease-detect")
@permissions_required("ai:predict")
def detect_disease():
    user = get_current_user()
    file_storage = request.files.get("image")
    record = AIPredictionService.detect_disease(
        user=user,
        file_storage=file_storage,
        farm_id=_parse_int_arg("farm_id"),
        plot_id=_parse_int_arg("plot_id"),
    )
    return jsonify({"status": "ok", "data": record}), 201


@ai_bp.get("/disease-detections")
@permissions_required("ai:history_read")
def list_disease_detections():
    user = get_current_user()
    page, per_page = get_pagination_params()
    data = AIPredictionService.list_disease_detections(
        user=user,
        page=page,
        per_page=per_page,
        farm_id=_parse_int_arg("farm_id"),
        plot_id=_parse_int_arg("plot_id"),
        severity=request.args.get("severity"),
    )
    return jsonify({"status": "ok", "data": data}), 200


@ai_bp.get("/disease-detections/image/<path:filename>")
def get_leaf_image(filename: str):
    safe_name = secure_filename(filename)
    if not safe_name or safe_name != filename:
        raise ApiError("Invalid image filename.", status_code=400, code="INVALID_FILENAME")
    leaf_dir = Path(current_app.config["UPLOAD_FOLDER"]) / "leaf_images"
    if not (leaf_dir / safe_name).is_file():
        raise ApiError("Leaf image not found.", status_code=404, code="IMAGE_NOT_FOUND")
    return send_from_directory(leaf_dir, safe_name)
