"""AI Model Registry & Prediction API Blueprint."""

from pathlib import Path

from flask import Blueprint, current_app, jsonify, request, send_from_directory
from werkzeug.utils import secure_filename

from agrimind.common.decorators import auth_required, get_current_user, permissions_required
from agrimind.common.errors import ApiError
from agrimind.common.pagination import get_pagination_params
from agrimind.schemas.ai_schemas import CropRecommendSchema
from agrimind.schemas.crop_rotation_schemas import RotationPlanCreateSchema, YieldSimulationSchema
from agrimind.schemas.disease_intelligence_schemas import (
    OutbreakAlertCreateSchema,
    SprayProtocolGenerateSchema,
)
from agrimind.services.agronomic_anomaly_service import AgronomicAnomalyService
from agrimind.services.ai_feedback_service import AiFeedbackService
from agrimind.services.ai_monitoring_service import AiMonitoringService
from agrimind.services.ai_prediction_service import AIPredictionService
from agrimind.services.ai_registry_service import AIModelRegistryService
from agrimind.services.crop_rotation_service import CropRotationService
from agrimind.services.disease_intelligence_service import DiseaseIntelligenceService
from agrimind.services.farm_ai_insights_service import FarmAiInsightsService
from agrimind.services.yield_forecast_service import YieldForecastService

ai_bp = Blueprint("ai", __name__)
crop_recommend_schema = CropRecommendSchema()
rotation_plan_schema = RotationPlanCreateSchema()
yield_sim_schema = YieldSimulationSchema()
outbreak_create_schema = OutbreakAlertCreateSchema()
spray_proto_schema = SprayProtocolGenerateSchema()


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


@ai_bp.get("/models/monitoring")
@permissions_required("ai:models_manage")
def get_model_monitoring():
    return jsonify({"status": "ok", "data": AiMonitoringService.get_monitoring_overview()}), 200


@ai_bp.post("/models/<int:model_id>/health-snapshot")
@permissions_required("ai:models_manage")
def capture_model_health_snapshot(model_id: int):
    actor = get_current_user()
    return jsonify({"status": "ok", "data": AiMonitoringService.capture_health_snapshot(actor, model_id)}), 201


@ai_bp.post("/models/rollback")
@permissions_required("ai:models_manage")
def rollback_ai_model():
    actor = get_current_user()
    body = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": AiMonitoringService.rollback_to_standby(actor, str(body.get("task_type") or ""))}), 200


@ai_bp.post("/models/<int:model_id>/drift-check")
@permissions_required("ai:models_manage")
def run_model_drift_check(model_id: int):
    actor = get_current_user()
    return jsonify({"status": "ok", "data": AiMonitoringService.evaluate_drift(actor, model_id)}), 201


@ai_bp.get("/models/drift-reports")
@permissions_required("ai:models_manage")
def list_model_drift_reports():
    return jsonify({"status": "ok", "data": {"items": AiMonitoringService.list_drift_reports()}}), 200


@ai_bp.get("/farms/<int:farm_id>/insights")
@permissions_required("ai:history_read")
def get_farm_ai_insights(farm_id: int):
    user = get_current_user()
    briefing = FarmAiInsightsService.get_farm_briefing(user, farm_id)
    return jsonify({"status": "ok", "data": briefing}), 200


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


@ai_bp.get("/crop-recommendations/<int:rec_id>/explain")
@permissions_required("ai:history_read")
def explain_crop_recommendation(rec_id: int):
    user = get_current_user()
    data = AIPredictionService.explain_crop_recommendation(user, rec_id)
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


@ai_bp.get("/disease-detections/<int:det_id>/confidence-report")
@permissions_required("ai:history_read")
def get_disease_confidence_report(det_id: int):
    user = get_current_user()
    data = AIPredictionService.get_disease_confidence_report(user, det_id)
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


@ai_bp.post("/rotation/recommend-sequence")
@permissions_required("ai:predict")
def recommend_rotation_sequence():
    user = get_current_user()
    body = request.get_json(silent=True) or {}
    plot_id = body.get("plot_id")
    if not isinstance(plot_id, int) or plot_id < 1:
        raise ApiError("Valid plot_id is required.", status_code=400, code="INVALID_PLOT")
    data = CropRotationService.recommend_sequence_for_plot(user, plot_id)
    return jsonify({"status": "ok", "data": data}), 200


@ai_bp.get("/rotation/plans")
@permissions_required("ai:history_read")
def list_rotation_plans():
    user = get_current_user()
    items = CropRotationService.list_plans(
        user, farm_id=_parse_int_arg("farm_id"), plot_id=_parse_int_arg("plot_id")
    )
    return jsonify({"status": "ok", "data": {"items": items}}), 200


@ai_bp.post("/rotation/plans")
@permissions_required("ai:predict")
def create_rotation_plan():
    user = get_current_user()
    payload = rotation_plan_schema.load(request.get_json(silent=True) or {})
    record = CropRotationService.create_plan(user, payload)
    return jsonify({"status": "ok", "data": record}), 201


@ai_bp.post("/rotation/plans/<int:plan_id>/activate")
@permissions_required("ai:predict")
def activate_rotation_plan(plan_id: int):
    user = get_current_user()
    body = request.get_json(silent=True) or {}
    apply_first = bool(body.get("apply_first_crop", True))
    record = CropRotationService.activate_plan(user, plan_id, apply_first_crop=apply_first)
    return jsonify({"status": "ok", "data": record}), 200


@ai_bp.post("/rotation/simulate-yield")
@permissions_required("ai:predict")
def simulate_crop_yield():
    payload = yield_sim_schema.load(request.get_json(silent=True) or {})
    data = CropRotationService.simulate_yield(payload)
    return jsonify({"status": "ok", "data": data}), 200


@ai_bp.get("/disease-intel/outbreaks")
@permissions_required("ai:history_read")
def list_disease_outbreaks():
    user = get_current_user()
    items = DiseaseIntelligenceService.list_outbreaks(
        user,
        district=request.args.get("district"),
        status=request.args.get("status"),
    )
    return jsonify({"status": "ok", "data": {"items": items}}), 200


@ai_bp.post("/disease-intel/outbreaks")
@permissions_required("ai:predict")
def create_disease_outbreak():
    user = get_current_user()
    payload = outbreak_create_schema.load(request.get_json(silent=True) or {})
    record = DiseaseIntelligenceService.create_outbreak_alert(user, payload)
    return jsonify({"status": "ok", "data": record}), 201


@ai_bp.post("/disease-intel/outbreaks/scan")
@permissions_required("ai:predict")
def scan_district_outbreaks():
    user = get_current_user()
    body = request.get_json(silent=True) or {}
    farm_id = body.get("farm_id")
    if not isinstance(farm_id, int) or farm_id < 1:
        raise ApiError("Valid farm_id is required.", status_code=400, code="INVALID_FARM")
    data = DiseaseIntelligenceService.scan_farm_district_outbreaks(user, farm_id)
    return jsonify({"status": "ok", "data": data}), 200


@ai_bp.post("/disease-intel/outbreaks/<int:alert_id>/status")
@permissions_required("ai:predict")
def update_outbreak_status(alert_id: int):
    user = get_current_user()
    body = request.get_json(silent=True) or {}
    status = body.get("status")
    if status not in {"monitoring", "active", "contained", "resolved"}:
        raise ApiError("Invalid outbreak status.", status_code=400, code="INVALID_STATUS")
    record = DiseaseIntelligenceService.update_outbreak_status(user, alert_id, status)
    return jsonify({"status": "ok", "data": record}), 200


@ai_bp.get("/disease-intel/protocols")
@permissions_required("ai:history_read")
def list_spray_protocols():
    user = get_current_user()
    items = DiseaseIntelligenceService.list_protocols(user, farm_id=_parse_int_arg("farm_id"))
    return jsonify({"status": "ok", "data": {"items": items}}), 200


@ai_bp.post("/disease-intel/protocols/generate")
@permissions_required("ai:predict")
def generate_spray_protocol():
    user = get_current_user()
    payload = spray_proto_schema.load(request.get_json(silent=True) or {})
    record = DiseaseIntelligenceService.generate_protocol(user, payload)
    return jsonify({"status": "ok", "data": record}), 201


@ai_bp.post("/disease-intel/protocols/<int:protocol_id>/advance-step")
@permissions_required("ai:predict")
def advance_spray_protocol_step(protocol_id: int):
    user = get_current_user()
    record = DiseaseIntelligenceService.advance_protocol_step(user, protocol_id)
    return jsonify({"status": "ok", "data": record}), 200


@ai_bp.post("/yield-forecasts")
@permissions_required("ai:predict")
def create_yield_forecast():
    user = get_current_user()
    body = request.get_json(silent=True) or {}
    record = YieldForecastService.generate_forecast(user, body)
    return jsonify({"status": "ok", "data": record}), 201


@ai_bp.get("/yield-forecasts")
@permissions_required("ai:history_read")
def list_yield_forecasts():
    user = get_current_user()
    items = YieldForecastService.list_forecasts(
        user,
        farm_id=_parse_int_arg("farm_id"),
        plot_id=_parse_int_arg("plot_id"),
    )
    return jsonify({"status": "ok", "data": {"items": items}}), 200


@ai_bp.post("/feedback")
@permissions_required("ai:predict")
def submit_ai_feedback():
    user = get_current_user()
    body = request.get_json(silent=True) or {}
    record = AiFeedbackService.submit_feedback(user, body)
    return jsonify({"status": "ok", "data": record}), 201


@ai_bp.get("/feedback")
@permissions_required("ai:history_read")
def list_ai_feedback():
    user = get_current_user()
    items = AiFeedbackService.list_feedback(
        user,
        recommendation_id=_parse_int_arg("recommendation_id"),
        detection_id=_parse_int_arg("detection_id"),
    )
    return jsonify({"status": "ok", "data": {"items": items}}), 200


@ai_bp.get("/feedback/accuracy-summary")
@permissions_required("ai:history_read")
def get_ai_feedback_accuracy_summary():
    user = get_current_user()
    summary = AiFeedbackService.accuracy_summary(user)
    return jsonify({"status": "ok", "data": summary}), 200


@ai_bp.post("/anomalies/scan")
@permissions_required("ai:predict")
def scan_agronomic_anomalies():
    user = get_current_user()
    body = request.get_json(silent=True) or {}
    farm_id = body.get("farm_id")
    if not isinstance(farm_id, int) or farm_id < 1:
        raise ApiError("Valid farm_id is required.", status_code=400, code="INVALID_FARM")
    data = AgronomicAnomalyService.scan_farm(user, farm_id)
    return jsonify({"status": "ok", "data": data}), 200


@ai_bp.get("/anomalies")
@permissions_required("ai:history_read")
def list_agronomic_anomalies():
    user = get_current_user()
    items = AgronomicAnomalyService.list_anomalies(
        user,
        farm_id=_parse_int_arg("farm_id"),
        status=request.args.get("status"),
    )
    return jsonify({"status": "ok", "data": {"items": items}}), 200


@ai_bp.post("/anomalies/<int:anomaly_id>/status")
@permissions_required("ai:predict")
def update_agronomic_anomaly_status(anomaly_id: int):
    user = get_current_user()
    body = request.get_json(silent=True) or {}
    record = AgronomicAnomalyService.update_status(user, anomaly_id, str(body.get("status") or ""))
    return jsonify({"status": "ok", "data": record}), 200
