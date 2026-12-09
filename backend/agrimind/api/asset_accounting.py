"""Phase 10 Fixed Assets & Depreciation API Blueprint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.services.asset_accounting_service import AssetAccountingService

accounting_bp = Blueprint("accounting", __name__)


@accounting_bp.get("/assets")
@permissions_required("finance:read")
def list_assets():
    return jsonify({"status": "ok", "data": {"items": AssetAccountingService.list_assets(get_current_user())}}), 200


@accounting_bp.post("/assets")
@permissions_required("finance:manage")
def create_asset():
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": AssetAccountingService.register_asset(get_current_user(), payload)}), 201


@accounting_bp.post("/assets/<int:asset_id>/depreciate")
@permissions_required("finance:manage")
def depreciate_asset(asset_id: int):
    payload = request.get_json(silent=True) or {}
    entry = AssetAccountingService.post_annual_depreciation(
        get_current_user(),
        asset_id,
        fiscal_year=payload.get("fiscal_year", "FY2026-27"),
        wdv_rate_pct=float(payload.get("wdv_rate_pct", 15.0)),
    )
    return jsonify({"status": "ok", "data": entry}), 201
