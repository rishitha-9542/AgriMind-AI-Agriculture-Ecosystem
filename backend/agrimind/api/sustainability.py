"""Phase 6 Regenerative Agriculture & Carbon Credit Registry API Blueprint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.services.carbon_ledger_service import CarbonLedgerService

sustainability_bp = Blueprint("sustainability", __name__)


@sustainability_bp.get("/carbon/practices")
@permissions_required("carbon:read")
def list_carbon_practices():
    user = get_current_user()
    farm_id_raw = request.args.get("farm_id")
    farm_id = int(farm_id_raw) if farm_id_raw and farm_id_raw.isdigit() else None
    page = max(1, int(request.args.get("page", 1)))
    per_page = min(100, max(1, int(request.args.get("per_page", 20))))
    return jsonify({"status": "ok", "data": CarbonLedgerService.list_practices(user, farm_id, page, per_page)}), 200


@sustainability_bp.post("/carbon/practices")
@permissions_required("carbon:manage")
def create_carbon_practice():
    user = get_current_user()
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": CarbonLedgerService.log_practice(user, payload)}), 201


@sustainability_bp.patch("/carbon/practices/<int:log_id>/verify")
@permissions_required("carbon:manage")
def verify_carbon_practice(log_id: int):
    user = get_current_user()
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": CarbonLedgerService.verify_practice(user, log_id, payload.get("notes"))}), 200


@sustainability_bp.get("/carbon/batches")
@permissions_required("carbon:read")
def list_carbon_batches():
    user = get_current_user()
    farm_id_raw = request.args.get("farm_id")
    farm_id = int(farm_id_raw) if farm_id_raw and farm_id_raw.isdigit() else None
    return jsonify({"status": "ok", "data": {"items": CarbonLedgerService.list_batches(user, farm_id)}}), 200


@sustainability_bp.post("/carbon/batches/mint")
@permissions_required("carbon:manage")
def mint_carbon_batch():
    user = get_current_user()
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": CarbonLedgerService.mint_credit_batch(user, payload)}), 201


@sustainability_bp.post("/carbon/batches/<int:batch_id>/retire")
@permissions_required("carbon:manage")
def retire_carbon_batch(batch_id: int):
    user = get_current_user()
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": CarbonLedgerService.retire_credit_batch(user, batch_id, payload)}), 200


@sustainability_bp.get("/carbon/scorecard/<int:farm_id>")
@permissions_required("carbon:read")
def farm_carbon_scorecard(farm_id: int):
    user = get_current_user()
    return jsonify({"status": "ok", "data": CarbonLedgerService.get_farm_scorecard(user, farm_id)}), 200


@sustainability_bp.post("/carbon/batches/<int:batch_id>/allocate")
@permissions_required("carbon:manage")
def allocate_carbon_batch_tranche(batch_id: int):
    user = get_current_user()
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": CarbonLedgerService.allocate_credit_tranche(user, batch_id, payload)}), 201


@sustainability_bp.get("/carbon/transfers")
@permissions_required("carbon:read")
def list_carbon_transfers():
    user = get_current_user()
    farm_raw = request.args.get("farm_id")
    batch_raw = request.args.get("batch_id")
    farm_id = int(farm_raw) if farm_raw and farm_raw.isdigit() else None
    batch_id = int(batch_raw) if batch_raw and batch_raw.isdigit() else None
    return jsonify({"status": "ok", "data": {"items": CarbonLedgerService.list_transfers(user, farm_id, batch_id)}}), 200
