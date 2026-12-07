"""Farmer Community API Blueprint."""

from flask import Blueprint, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.common.pagination import get_pagination_params
from agrimind.schemas.community_schemas import CommunityPostCreateSchema, CommunityReplyCreateSchema
from agrimind.services.advisory_reputation_service import AdvisoryReputationService
from agrimind.services.community_service import CommunityService

community_bp = Blueprint("community", __name__)
post_create_schema = CommunityPostCreateSchema()
reply_create_schema = CommunityReplyCreateSchema()


@community_bp.get("/posts")
@permissions_required("community:read")
def list_posts():
    page, per_page = get_pagination_params()
    resolved_only = request.args.get("resolved_only", "").lower() in ("1", "true", "yes")
    data = CommunityService.list_posts(
        page=page,
        per_page=per_page,
        category=request.args.get("category"),
        crop_tag=request.args.get("crop_tag"),
        resolved_only=resolved_only,
        search=request.args.get("search"),
    )
    return jsonify({"status": "ok", "data": data}), 200


@community_bp.post("/posts")
@permissions_required("community:post")
def create_post():
    user = get_current_user()
    payload = post_create_schema.load(request.get_json(silent=True) or {})
    data = CommunityService.create_post(user, payload)
    return jsonify({"status": "ok", "data": data}), 201


@community_bp.get("/posts/<int:post_id>")
@permissions_required("community:read")
def get_post(post_id: int):
    data = CommunityService.get_post(post_id)
    return jsonify({"status": "ok", "data": data}), 200


@community_bp.post("/posts/<int:post_id>/replies")
@permissions_required("community:post")
def create_reply(post_id: int):
    user = get_current_user()
    payload = reply_create_schema.load(request.get_json(silent=True) or {})
    data = CommunityService.add_reply(user, post_id, payload["body"])
    return jsonify({"status": "ok", "data": data}), 201


@community_bp.post("/posts/<int:post_id>/upvote")
@permissions_required("community:post")
def toggle_upvote(post_id: int):
    user = get_current_user()
    data = CommunityService.toggle_upvote(user, post_id)
    return jsonify({"status": "ok", "data": data}), 200


@community_bp.post("/posts/<int:post_id>/replies/<int:reply_id>/accept")
@permissions_required("community:post")
def accept_reply(post_id: int, reply_id: int):
    user = get_current_user()
    data = CommunityService.accept_reply(user, post_id, reply_id)
    return jsonify({"status": "ok", "data": data}), 200


@community_bp.delete("/posts/<int:post_id>")
@permissions_required("community:post")
def delete_post(post_id: int):
    user = get_current_user()
    CommunityService.delete_post(user, post_id)
    return jsonify({"status": "ok", "message": "Community post deleted successfully."}), 200


@community_bp.get("/contributors")
@permissions_required("community:read")
def list_community_contributors():
    data = AdvisoryReputationService.get_community_contributors(limit=10)
    return jsonify({"status": "ok", "data": data}), 200


@community_bp.get("/stats")
@permissions_required("community:read")
def get_community_stats():
    data = AdvisoryReputationService.get_community_stats()
    return jsonify({"status": "ok", "data": data}), 200
