"""Phase 9 Nutrient Prescriptions, Pest IPM & Seed Certification API Blueprint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.services.agronomy_prescriptions_service import AgronomyPrescriptionService

agronomy_rx_bp = Blueprint("agronomy_rx", __name__)


@agronomy_rx_bp.get("/nutrients")
@permissions_required("soil:read")
def list_nutrients():
    p_raw = request.args.get("plot_id")
    plot_id = int(p_raw) if p_raw and p_raw.isdigit() else None
    return jsonify({"status": "ok", "data": {"items": AgronomyPrescriptionService.list_nutrient_blends(get_current_user(), plot_id)}}), 200


@agronomy_rx_bp.post("/nutrients")
@permissions_required("soil:manage")
def create_nutrient_blend():
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": AgronomyPrescriptionService.generate_nutrient_blend(get_current_user(), payload)}), 201


@agronomy_rx_bp.get("/pest-ipm")
@permissions_required("soil:read")
def list_pest_ipm():
    return jsonify({"status": "ok", "data": {"items": AgronomyPrescriptionService.list_pest_alerts(get_current_user())}}), 200


@agronomy_rx_bp.post("/pest-ipm")
@permissions_required("soil:manage")
def create_pest_ipm():
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": AgronomyPrescriptionService.evaluate_pest_ipm(get_current_user(), payload)}), 201


@agronomy_rx_bp.get("/seed-certifications")
@permissions_required("soil:read")
def list_seed_certs():
    return jsonify({"status": "ok", "data": {"items": AgronomyPrescriptionService.list_seed_certifications(get_current_user())}}), 200


@agronomy_rx_bp.post("/seed-certifications")
@permissions_required("soil:manage")
def create_seed_cert():
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "ok", "data": AgronomyPrescriptionService.certify_seed_lot(get_current_user(), payload)}), 201
