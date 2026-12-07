"""Expert Consultation API Blueprint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.common.pagination import get_pagination_params
from agrimind.schemas.consultation_schemas import (
    ConsultationCreateSchema,
    ConsultationMessageSchema,
    ConsultationRateSchema,
    ConsultationResolveSchema,
    ExpertAvailabilitySlotCreateSchema,
)
from agrimind.services.advisory_reputation_service import AdvisoryReputationService
from agrimind.services.consultation_service import ConsultationService

consultations_bp = Blueprint("consultations", __name__)
create_schema = ConsultationCreateSchema()
message_schema = ConsultationMessageSchema()
resolve_schema = ConsultationResolveSchema()
rate_schema = ConsultationRateSchema()
slot_create_schema = ExpertAvailabilitySlotCreateSchema()


@consultations_bp.get("/experts")
@permissions_required("consultation:read")
def list_experts():
    return jsonify({"status": "ok", "data": {"items": ConsultationService.list_experts()}}), 200


@consultations_bp.get("")
@permissions_required("consultation:read")
def list_consultations():
    user = get_current_user()
    page, per_page = get_pagination_params()
    data = ConsultationService.list_consultations(
        user, page, per_page, status=request.args.get("status"), topic=request.args.get("topic")
    )
    return jsonify({"status": "ok", "data": data}), 200


@consultations_bp.post("")
@permissions_required("consultation:request")
def create_consultation():
    user = get_current_user()
    payload = create_schema.load(request.get_json(silent=True) or {})
    data = ConsultationService.create_consultation(user, payload)
    return jsonify({"status": "ok", "data": data}), 201


@consultations_bp.get("/<int:consultation_id>")
@permissions_required("consultation:read")
def get_consultation(consultation_id: int):
    user = get_current_user()
    data = ConsultationService.get_consultation(user, consultation_id)
    return jsonify({"status": "ok", "data": data}), 200


@consultations_bp.post("/<int:consultation_id>/messages")
@permissions_required("consultation:read")
def post_consultation_message(consultation_id: int):
    user = get_current_user()
    payload = message_schema.load(request.get_json(silent=True) or {})
    data = ConsultationService.post_message(user, consultation_id, payload)
    return jsonify({"status": "ok", "data": data}), 201


@consultations_bp.post("/<int:consultation_id>/schedule")
@permissions_required("consultation:advise")
def schedule_consultation(consultation_id: int):
    user = get_current_user()
    data = ConsultationService.schedule_consultation(user, consultation_id)
    return jsonify({"status": "ok", "data": data}), 200


@consultations_bp.post("/<int:consultation_id>/resolve")
@permissions_required("consultation:advise")
def resolve_consultation(consultation_id: int):
    user = get_current_user()
    payload = resolve_schema.load(request.get_json(silent=True) or {})
    data = ConsultationService.resolve_consultation(user, consultation_id, payload)
    return jsonify({"status": "ok", "data": data}), 200


@consultations_bp.post("/<int:consultation_id>/rate")
@permissions_required("consultation:request")
def rate_consultation(consultation_id: int):
    user = get_current_user()
    payload = rate_schema.load(request.get_json(silent=True) or {})
    data = ConsultationService.rate_consultation(user, consultation_id, payload["rating"])
    return jsonify({"status": "ok", "data": data}), 200


@consultations_bp.get("/experts/<int:expert_id>/slots")
@permissions_required("consultation:read")
def list_expert_slots(expert_id: int):
    return jsonify({"status": "ok", "data": {"items": ConsultationService.list_expert_slots(expert_id)}}), 200


@consultations_bp.post("/slots")
@permissions_required("consultation:advise")
def create_availability_slot():
    user = get_current_user()
    payload = slot_create_schema.load(request.get_json(silent=True) or {})
    data = ConsultationService.create_availability_slot(user, payload)
    return jsonify({"status": "ok", "data": data}), 201


@consultations_bp.delete("/slots/<int:slot_id>")
@permissions_required("consultation:advise")
def delete_availability_slot(slot_id: int):
    user = get_current_user()
    ConsultationService.delete_availability_slot(user, slot_id)
    return jsonify({"status": "ok", "message": "Availability slot deleted successfully."}), 200


@consultations_bp.get("/analytics")
@permissions_required("consultation:read")
def get_consultation_analytics():
    user = get_current_user()
    data = ConsultationService.get_analytics(user)
    return jsonify({"status": "ok", "data": data}), 200


@consultations_bp.get("/<int:consultation_id>/followups")
@permissions_required("consultation:read")
def list_consultation_followups(consultation_id: int):
    user = get_current_user()
    data = AdvisoryReputationService.list_followups(user, consultation_id)
    return jsonify({"status": "ok", "data": data}), 200


@consultations_bp.post("/<int:consultation_id>/followups")
@permissions_required("consultation:advise")
def create_consultation_followup(consultation_id: int):
    user = get_current_user()
    payload = request.get_json(silent=True) or {}
    data = AdvisoryReputationService.create_followup(user, consultation_id, payload)
    return jsonify({"status": "ok", "data": data}), 201


@consultations_bp.post("/followups/<int:task_id>/complete")
@permissions_required("consultation:read")
def complete_consultation_followup(task_id: int):
    user = get_current_user()
    data = AdvisoryReputationService.complete_followup(user, task_id)
    return jsonify({"status": "ok", "data": data}), 200
