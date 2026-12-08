"""Phase 6 IoT Device Registry, Telemetry Ingestion & Alert Rules API Blueprint."""

from flask import Blueprint, Response, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.common.errors import ApiError
from agrimind.common.pagination import get_pagination_params
from agrimind.schemas.iot_schemas import (
    IotAlertRuleCreateSchema,
    IotDeviceCreateSchema,
    IotDeviceUpdateSchema,
    IotTelemetryIngestSchema,
)
from agrimind.schemas.iot_automation_schemas import (
    IotAutomationTriggerCreateSchema,
    IotAutomationTriggerUpdateSchema,
)
from agrimind.services.iot_automation_service import IotAutomationService
from agrimind.services.iot_service import IotService

iot_bp = Blueprint("iot", __name__)
device_create_schema = IotDeviceCreateSchema()
device_update_schema = IotDeviceUpdateSchema()
telemetry_schema = IotTelemetryIngestSchema()
rule_create_schema = IotAlertRuleCreateSchema()
automation_create_schema = IotAutomationTriggerCreateSchema()
automation_update_schema = IotAutomationTriggerUpdateSchema()


def _parse_int_arg(name: str) -> int | None:
    raw = request.args.get(name)
    if raw is None or raw == "":
        return None
    if not raw.isdigit():
        raise ApiError(f"Invalid integer value for '{name}'.", status_code=400, code="INVALID_PARAMETER")
    return int(raw)


@iot_bp.get("/devices")
@permissions_required("iot:read")
def list_devices():
    user = get_current_user()
    page, per_page = get_pagination_params()
    data = IotService.list_devices(
        user=user,
        page=page,
        per_page=per_page,
        farm_id=_parse_int_arg("farm_id"),
        device_type=request.args.get("device_type"),
        status=request.args.get("status"),
    )
    return jsonify({"status": "ok", "data": data}), 200


@iot_bp.post("/devices")
@permissions_required("iot:manage")
def register_device():
    user = get_current_user()
    payload = device_create_schema.load(request.get_json(silent=True) or {})
    record = IotService.register_device(user, payload)
    return jsonify({"status": "ok", "data": record}), 201


@iot_bp.get("/devices/<int:device_id>")
@permissions_required("iot:read")
def get_device(device_id: int):
    user = get_current_user()
    record = IotService.get_device(user, device_id)
    return jsonify({"status": "ok", "data": record}), 200


@iot_bp.patch("/devices/<int:device_id>")
@permissions_required("iot:manage")
def update_device(device_id: int):
    user = get_current_user()
    payload = device_update_schema.load(request.get_json(silent=True) or {})
    record = IotService.update_device(user, device_id, payload)
    return jsonify({"status": "ok", "data": record}), 200


@iot_bp.post("/devices/<int:device_id>/rotate-key")
@permissions_required("iot:manage")
def rotate_device_key(device_id: int):
    user = get_current_user()
    record = IotService.rotate_device_key(user, device_id)
    return jsonify({"status": "ok", "data": record}), 200


@iot_bp.post("/telemetry")
@permissions_required("iot:manage")
def ingest_telemetry():
    user = get_current_user()
    payload = telemetry_schema.load(request.get_json(silent=True) or {})
    record = IotService.ingest_authenticated_telemetry(user, payload)
    return jsonify({"status": "ok", "data": record}), 201


@iot_bp.post("/ingest")
def ingest_hardware_webhook():
    payload = telemetry_schema.load(request.get_json(silent=True) or {})
    raw_key = request.headers.get("X-Device-Key")
    record = IotService.ingest_hardware_webhook(raw_key, payload)
    return jsonify({"status": "ok", "data": record}), 201


@iot_bp.post("/telemetry/batch")
@permissions_required("iot:manage")
def ingest_telemetry_batch():
    user = get_current_user()
    body = request.get_json(silent=True) or {}
    packets = [telemetry_schema.load(p) for p in (body.get("packets") or [])]
    data = IotService.ingest_batch_telemetry(
        user=user,
        device_id=body.get("device_id"),
        device_uid=body.get("device_uid"),
        packets=packets,
    )
    return jsonify({"status": "ok", "data": data}), 201


@iot_bp.post("/ingest/batch")
def ingest_hardware_batch_webhook():
    body = request.get_json(silent=True) or {}
    packets = [telemetry_schema.load(p) for p in (body.get("packets") or [])]
    raw_key = request.headers.get("X-Device-Key")
    data = IotService.ingest_hardware_batch(raw_key, body.get("device_uid"), packets)
    return jsonify({"status": "ok", "data": data}), 201


@iot_bp.post("/devices/heartbeat-sweep")
@permissions_required("iot:manage")
def run_iot_heartbeat_sweep():
    user = get_current_user()
    body = request.get_json(silent=True) or {}
    farm_id = body.get("farm_id")
    if farm_id is not None and (not isinstance(farm_id, int) or farm_id < 1):
        raise ApiError("Valid farm_id is required.", status_code=400, code="INVALID_FARM")
    data = IotService.heartbeat_sweep(user, farm_id=farm_id)
    return jsonify({"status": "ok", "data": data}), 200


@iot_bp.get("/devices/fleet-health")
@permissions_required("iot:read")
def get_iot_fleet_health():
    user = get_current_user()
    data = IotService.get_fleet_health(user, farm_id=_parse_int_arg("farm_id"))
    return jsonify({"status": "ok", "data": data}), 200


@iot_bp.get("/devices/<int:device_id>/calibrations")
@permissions_required("iot:read")
def list_device_calibrations(device_id: int):
    user = get_current_user()
    items = IotService.list_calibrations(user, device_id)
    return jsonify({"status": "ok", "data": {"items": items}}), 200


@iot_bp.post("/devices/<int:device_id>/calibrations")
@permissions_required("iot:manage")
def create_device_calibration(device_id: int):
    user = get_current_user()
    body = request.get_json(silent=True) or {}
    record = IotService.record_calibration(user, device_id, body)
    return jsonify({"status": "ok", "data": record}), 201


@iot_bp.get("/readings")
@permissions_required("iot:read")
def list_readings():
    user = get_current_user()
    page, per_page = get_pagination_params()
    anomalies_only = str(request.args.get("anomalies_only", "")).lower() in {"1", "true", "yes"}
    data = IotService.list_readings(
        user=user,
        page=page,
        per_page=per_page,
        farm_id=_parse_int_arg("farm_id"),
        plot_id=_parse_int_arg("plot_id"),
        device_id=_parse_int_arg("device_id"),
        anomalies_only=anomalies_only,
    )
    return jsonify({"status": "ok", "data": data}), 200


@iot_bp.get("/readings/export.csv")
@permissions_required("iot:read")
def export_readings_csv():
    user = get_current_user()
    csv_text = IotService.export_readings_csv(
        user=user,
        farm_id=_parse_int_arg("farm_id"),
        device_id=_parse_int_arg("device_id"),
    )
    return Response(
        csv_text,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=iot_telemetry_readings.csv"},
    )


@iot_bp.get("/devices/<int:device_id>/analytics")
@permissions_required("iot:read")
def get_device_analytics(device_id: int):
    user = get_current_user()
    limit = _parse_int_arg("limit") or 30
    data = IotService.get_device_analytics(user, device_id, limit=limit)
    return jsonify({"status": "ok", "data": data}), 200


@iot_bp.get("/rules")
@permissions_required("iot:read")
def list_rules():
    user = get_current_user()
    items = IotService.list_rules(user, farm_id=_parse_int_arg("farm_id"))
    return jsonify({"status": "ok", "data": {"items": items}}), 200


@iot_bp.post("/rules")
@permissions_required("iot:manage")
def create_rule():
    user = get_current_user()
    payload = rule_create_schema.load(request.get_json(silent=True) or {})
    record = IotService.create_rule(user, payload)
    return jsonify({"status": "ok", "data": record}), 201


@iot_bp.delete("/rules/<int:rule_id>")
@permissions_required("iot:manage")
def delete_rule(rule_id: int):
    user = get_current_user()
    IotService.delete_rule(user, rule_id)
    return jsonify({"status": "ok", "data": {"deleted": True, "id": rule_id}}), 200


@iot_bp.get("/rule-alerts")
@permissions_required("iot:read")
def list_rule_alerts():
    user = get_current_user()
    items = IotService.list_rule_alerts(
        user,
        farm_id=_parse_int_arg("farm_id"),
        status=request.args.get("status"),
    )
    return jsonify({"status": "ok", "data": {"items": items}}), 200


@iot_bp.post("/rule-alerts/<int:alert_id>/status")
@permissions_required("iot:manage")
def update_rule_alert_status(alert_id: int):
    user = get_current_user()
    body = request.get_json(silent=True) or {}
    record = IotService.update_rule_alert_status(user, alert_id, str(body.get("status") or ""))
    return jsonify({"status": "ok", "data": record}), 200


@iot_bp.get("/gateways/sync")
@permissions_required("iot:read")
def list_edge_gateway_syncs():
    user = get_current_user()
    items = IotService.list_edge_gateway_syncs(user, farm_id=_parse_int_arg("farm_id"))
    return jsonify({"status": "ok", "data": {"items": items}}), 200


@iot_bp.post("/gateways/sync")
@permissions_required("iot:manage")
def sync_edge_gateway_batch():
    user = get_current_user()
    body = request.get_json(silent=True) or {}
    rec = IotService.sync_edge_gateway_batch(user, body)
    return jsonify({"status": "ok", "data": rec}), 201


@iot_bp.get("/automations")
@permissions_required("iot:read")
def list_automations():
    user = get_current_user()
    items = IotAutomationService.list_triggers(user, farm_id=_parse_int_arg("farm_id"))
    return jsonify({"status": "ok", "data": {"items": items}}), 200


@iot_bp.post("/automations")
@permissions_required("iot:manage")
def create_automation():
    user = get_current_user()
    payload = automation_create_schema.load(request.get_json(silent=True) or {})
    record = IotAutomationService.create_trigger(user, payload)
    return jsonify({"status": "ok", "data": record}), 201


@iot_bp.patch("/automations/<int:trigger_id>")
@permissions_required("iot:manage")
def update_automation(trigger_id: int):
    user = get_current_user()
    payload = automation_update_schema.load(request.get_json(silent=True) or {})
    record = IotAutomationService.update_trigger(user, trigger_id, payload)
    return jsonify({"status": "ok", "data": record}), 200


@iot_bp.post("/automations/<int:trigger_id>/simulate")
@permissions_required("iot:manage")
def simulate_automation(trigger_id: int):
    user = get_current_user()
    data = IotAutomationService.simulate_trigger(user, trigger_id)
    return jsonify({"status": "ok", "data": data}), 200


@iot_bp.get("/automations/executions")
@permissions_required("iot:read")
def list_automation_executions():
    user = get_current_user()
    page, per_page = get_pagination_params()
    data = IotAutomationService.list_executions(
        user, page=page, per_page=per_page, farm_id=_parse_int_arg("farm_id")
    )
    return jsonify({"status": "ok", "data": data}), 200


@iot_bp.get("/automations/summary")
@permissions_required("iot:read")
def get_automation_summary():
    user = get_current_user()
    data = IotAutomationService.get_summary(user, farm_id=_parse_int_arg("farm_id"))
    return jsonify({"status": "ok", "data": data}), 200
