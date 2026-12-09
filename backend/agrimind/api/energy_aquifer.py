"""Phase 9 Solar Microgrid & Aquifer Sustainability API Blueprint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.services.energy_aquifer_service import EnergyAquiferService

energy_bp = Blueprint("energy", __name__)


@energy_bp.get("/arrays")
@permissions_required("irrigation:read")
def list_arrays():
    return jsonify({"status": "ok", "data": {"items": EnergyAquiferService.list_arrays(get_current_user())}}), 200


@energy_bp.post("/arrays")
@permissions_required("irrigation:manage")
def create_array():
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": EnergyAquiferService.create_array(get_current_user(), payload)}), 201


@energy_bp.get("/aquifer-logs")
@permissions_required("irrigation:read")
def list_aquifer():
    return jsonify({"status": "ok", "data": {"items": EnergyAquiferService.list_aquifer_logs(get_current_user())}}), 200


@energy_bp.post("/aquifer-logs")
@permissions_required("irrigation:manage")
def create_aquifer():
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": EnergyAquiferService.log_aquifer_drawdown(get_current_user(), payload)}), 201


@energy_bp.get("/net-metering")
@permissions_required("irrigation:read")
def list_net_metering():
    return jsonify({"status": "ok", "data": {"items": EnergyAquiferService.list_net_metering(get_current_user())}}), 200


@energy_bp.post("/net-metering")
@permissions_required("irrigation:manage")
def create_net_metering():
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": EnergyAquiferService.log_net_metering(get_current_user(), payload)}), 201
