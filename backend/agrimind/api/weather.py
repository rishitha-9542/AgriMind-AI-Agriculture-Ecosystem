"""Phase 6 Micro-Climate Weather & Agrometeorological Advisories API Blueprint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.common.errors import ApiError
from agrimind.common.pagination import get_pagination_params
from agrimind.schemas.weather_schemas import WeatherAdvisoryCreateSchema, WeatherObservationCreateSchema
from agrimind.schemas.climate_resilience_schemas import (
    ClimateAssessmentCreateSchema,
    ContingencyPlanCreateSchema,
    ContingencyTransitionSchema,
)
from agrimind.services.climate_resilience_service import ClimateResilienceService
from agrimind.services.weather_service import WeatherService

weather_bp = Blueprint("weather", __name__)
obs_create_schema = WeatherObservationCreateSchema()
adv_create_schema = WeatherAdvisoryCreateSchema()
assess_create_schema = ClimateAssessmentCreateSchema()
plan_create_schema = ContingencyPlanCreateSchema()
plan_transition_schema = ContingencyTransitionSchema()


def _parse_int_arg(name: str) -> int | None:
    raw = request.args.get(name)
    if raw is None or raw == "":
        return None
    if not raw.isdigit():
        raise ApiError(f"Invalid integer value for '{name}'.", status_code=400, code="INVALID_PARAMETER")
    return int(raw)


@weather_bp.get("/observations")
@permissions_required("weather:read")
def list_observations():
    user = get_current_user()
    page, per_page = get_pagination_params()
    data = WeatherService.list_observations(
        user=user,
        page=page,
        per_page=per_page,
        farm_id=_parse_int_arg("farm_id"),
        record_kind=request.args.get("record_kind"),
    )
    return jsonify({"status": "ok", "data": data}), 200


@weather_bp.post("/observations")
@permissions_required("weather:manage")
def log_observation():
    user = get_current_user()
    payload = obs_create_schema.load(request.get_json(silent=True) or {})
    record = WeatherService.log_observation(user, payload)
    return jsonify({"status": "ok", "data": record}), 201


@weather_bp.post("/sync-iot")
@permissions_required("weather:manage")
def sync_iot_weather():
    user = get_current_user()
    body = request.get_json(silent=True) or {}
    farm_id = body.get("farm_id")
    if not isinstance(farm_id, int) or farm_id < 1:
        raise ApiError("Valid farm_id is required.", status_code=400, code="INVALID_FARM")
    record = WeatherService.sync_from_iot_weather_node(user, farm_id)
    return jsonify({"status": "ok", "data": record}), 201


@weather_bp.get("/farms/<int:farm_id>/summary")
@permissions_required("weather:read")
def farm_weather_summary(farm_id: int):
    user = get_current_user()
    days = _parse_int_arg("days") or 14
    data = WeatherService.get_farm_weather_summary(user, farm_id, days=days)
    return jsonify({"status": "ok", "data": data}), 200


@weather_bp.get("/advisories")
@permissions_required("weather:read")
def list_advisories():
    user = get_current_user()
    items = WeatherService.list_advisories(
        user,
        farm_id=_parse_int_arg("farm_id"),
        status=request.args.get("status"),
    )
    return jsonify({"status": "ok", "data": {"items": items}}), 200


@weather_bp.post("/advisories")
@permissions_required("weather:manage")
def create_advisory():
    user = get_current_user()
    payload = adv_create_schema.load(request.get_json(silent=True) or {})
    record = WeatherService.create_advisory(user, payload)
    return jsonify({"status": "ok", "data": record}), 201


@weather_bp.post("/advisories/<int:advisory_id>/acknowledge")
@permissions_required("weather:manage")
def acknowledge_advisory(advisory_id: int):
    user = get_current_user()
    record = WeatherService.transition_advisory(user, advisory_id, "acknowledged")
    return jsonify({"status": "ok", "data": record}), 200


@weather_bp.post("/advisories/<int:advisory_id>/resolve")
@permissions_required("weather:manage")
def resolve_advisory(advisory_id: int):
    user = get_current_user()
    record = WeatherService.transition_advisory(user, advisory_id, "resolved")
    return jsonify({"status": "ok", "data": record}), 200


@weather_bp.get("/resilience/playbooks")
@permissions_required("weather:read")
def list_default_playbooks():
    return jsonify({"status": "ok", "data": {"items": ClimateResilienceService.get_default_playbooks()}}), 200


@weather_bp.get("/resilience/assessments")
@permissions_required("weather:read")
def list_climate_assessments():
    user = get_current_user()
    items = ClimateResilienceService.list_assessments(user, farm_id=_parse_int_arg("farm_id"))
    return jsonify({"status": "ok", "data": {"items": items}}), 200


@weather_bp.post("/resilience/assessments/evaluate")
@permissions_required("weather:manage")
def evaluate_climate_resilience():
    user = get_current_user()
    payload = assess_create_schema.load(request.get_json(silent=True) or {})
    record = ClimateResilienceService.evaluate_farm_resilience(user, payload)
    return jsonify({"status": "ok", "data": record}), 201


@weather_bp.get("/resilience/plans")
@permissions_required("weather:read")
def list_contingency_plans():
    user = get_current_user()
    items = ClimateResilienceService.list_plans(user, farm_id=_parse_int_arg("farm_id"))
    return jsonify({"status": "ok", "data": {"items": items}}), 200


@weather_bp.post("/resilience/plans")
@permissions_required("weather:manage")
def create_contingency_plan():
    user = get_current_user()
    payload = plan_create_schema.load(request.get_json(silent=True) or {})
    record = ClimateResilienceService.create_plan(user, payload)
    return jsonify({"status": "ok", "data": record}), 201


@weather_bp.post("/resilience/plans/<int:plan_id>/transition")
@permissions_required("weather:manage")
def transition_contingency_plan(plan_id: int):
    user = get_current_user()
    payload = plan_transition_schema.load(request.get_json(silent=True) or {})
    record = ClimateResilienceService.transition_plan(
        user, plan_id, payload["status"], outcome_notes=payload.get("outcome_notes")
    )
    return jsonify({"status": "ok", "data": record}), 200


@weather_bp.post("/farms/<int:farm_id>/extremes-scan")
@permissions_required("weather:manage")
def scan_farm_microclimate_extremes(farm_id: int):
    user = get_current_user()
    data = WeatherService.scan_farm_extremes(user, farm_id)
    return jsonify({"status": "ok", "data": data}), 200


@weather_bp.get("/farms/<int:farm_id>/extremes")
@permissions_required("weather:read")
def list_farm_microclimate_extremes(farm_id: int):
    user = get_current_user()
    items = WeatherService.list_farm_extremes(user, farm_id)
    return jsonify({"status": "ok", "data": {"items": items}}), 200


@weather_bp.post("/extremes/<int:event_id>/resolve")
@permissions_required("weather:manage")
def resolve_farm_microclimate_extreme(event_id: int):
    user = get_current_user()
    record = WeatherService.resolve_extreme_event(user, event_id)
    return jsonify({"status": "ok", "data": record}), 200
