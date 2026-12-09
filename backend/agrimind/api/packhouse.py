"""Phase 9 Cold-Chain Packhouse API Blueprint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.services.packhouse_service import PackhouseService

packhouse_bp = Blueprint("packhouse", __name__)


@packhouse_bp.get("/facilities")
@permissions_required("logistics:read")
def list_facilities():
    return jsonify({"status": "ok", "data": {"items": PackhouseService.list_facilities(get_current_user())}}), 200


@packhouse_bp.post("/facilities")
@permissions_required("logistics:manage")
def create_facility():
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": PackhouseService.create_facility(get_current_user(), payload)}), 201


@packhouse_bp.get("/batches")
@permissions_required("logistics:read")
def list_batches():
    fac_raw = request.args.get("facility_id")
    fac_id = int(fac_raw) if fac_raw and fac_raw.isdigit() else None
    return jsonify({"status": "ok", "data": {"items": PackhouseService.list_batches(get_current_user(), facility_id=fac_id)}}), 200


@packhouse_bp.post("/batches")
@permissions_required("logistics:manage")
def create_batch():
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": PackhouseService.create_precooling_batch(get_current_user(), payload)}), 201


@packhouse_bp.post("/telemetry")
@permissions_required("logistics:manage")
def ingest_telemetry():
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": PackhouseService.ingest_chamber_telemetry(get_current_user(), payload)}), 201


@packhouse_bp.post("/batches/<int:batch_id>/dispatch")
@permissions_required("logistics:manage")
def dispatch_batch(batch_id: int):
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": PackhouseService.dispatch_fefo(get_current_user(), batch_id, payload)}), 201


@packhouse_bp.get("/manifests")
@permissions_required("logistics:read")
def list_manifests():
    return jsonify({"status": "ok", "data": {"items": PackhouseService.list_manifests(get_current_user())}}), 200
