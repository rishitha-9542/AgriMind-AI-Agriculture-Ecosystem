"""Phase 9 Agri-Fintech e-NWR & Input Credit API Blueprint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.services.agri_fintech_service import AgriFintechService

fintech_bp = Blueprint("fintech", __name__)


@fintech_bp.get("/enwrs")
@permissions_required("finance:read")
def list_enwrs():
    return jsonify({"status": "ok", "data": {"items": AgriFintechService.list_enwrs(get_current_user())}}), 200


@fintech_bp.post("/enwrs")
@permissions_required("finance:manage")
def issue_enwr():
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": AgriFintechService.issue_enwr(get_current_user(), payload)}), 201


@fintech_bp.get("/pledge-loans")
@permissions_required("finance:read")
def list_pledge_loans():
    return jsonify({"status": "ok", "data": {"items": AgriFintechService.list_pledge_loans(get_current_user())}}), 200


@fintech_bp.post("/enwrs/<int:enwr_id>/pledge")
@permissions_required("finance:manage")
def pledge_enwr(enwr_id: int):
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": AgriFintechService.create_pledge_loan(get_current_user(), enwr_id, payload)}), 201


@fintech_bp.post("/pledge-loans/<int:loan_id>/mark-to-market")
@permissions_required("finance:manage")
def mark_to_market(loan_id: int):
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": AgriFintechService.mark_to_market(get_current_user(), loan_id, float(payload.get("benchmark_price_inr_qtl", 0)))}), 200


@fintech_bp.post("/pledge-loans/<int:loan_id>/repay")
@permissions_required("finance:manage")
def repay_loan(loan_id: int):
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": AgriFintechService.repay_and_release(get_current_user(), loan_id, float(payload.get("amount_inr", 0)))}), 200


@fintech_bp.get("/credit-lines")
@permissions_required("finance:read")
def list_credit_lines():
    return jsonify({"status": "ok", "data": {"items": AgriFintechService.list_credit_lines(get_current_user())}}), 200


@fintech_bp.post("/credit-lines")
@permissions_required("finance:manage")
def create_credit_line():
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": AgriFintechService.create_credit_line(get_current_user(), payload)}), 201
