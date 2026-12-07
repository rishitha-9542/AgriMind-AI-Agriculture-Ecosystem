"""User profile, avatar upload, and personal activity history endpoints."""

from pathlib import Path
from flask import Blueprint, current_app, jsonify, request, send_from_directory
from werkzeug.utils import secure_filename

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.common.errors import ApiError
from agrimind.common.pagination import get_pagination_params
from agrimind.schemas.auth_schemas import ProfileUpdateSchema
from agrimind.services.profile_service import ProfileService

profile_bp = Blueprint("profile", __name__)
profile_update_schema = ProfileUpdateSchema()


@profile_bp.get("")
@permissions_required("profile:manage_own")
def get_my_profile():
    user = get_current_user()
    data = ProfileService.get_profile(user)
    return jsonify({"status": "ok", "data": data}), 200


@profile_bp.put("")
@permissions_required("profile:manage_own")
def update_my_profile():
    user = get_current_user()
    payload = profile_update_schema.load(request.get_json(silent=True) or {})
    data = ProfileService.update_profile(user, payload)
    return jsonify({"status": "ok", "data": data}), 200


@profile_bp.post("/image")
@permissions_required("profile:manage_own")
def upload_profile_image():
    user = get_current_user()
    file_storage = request.files.get("image")
    data = ProfileService.update_profile_image(user, file_storage)
    return jsonify({"status": "ok", "data": data}), 200


@profile_bp.get("/image/<path:filename>")
def get_profile_image(filename: str):
    safe_name = secure_filename(filename)
    if not safe_name or safe_name != filename:
        raise ApiError("Invalid image filename.", status_code=400, code="INVALID_FILENAME")
    profiles_dir = Path(current_app.config["UPLOAD_FOLDER"]) / "profiles"
    if not (profiles_dir / safe_name).is_file():
        raise ApiError("Profile image not found.", status_code=404, code="IMAGE_NOT_FOUND")
    return send_from_directory(profiles_dir, safe_name)


@profile_bp.get("/activity")
@permissions_required("profile:manage_own")
def get_my_activity():
    user = get_current_user()
    page, per_page = get_pagination_params()
    data = ProfileService.get_activity_history(user, page=page, per_page=per_page)
    return jsonify({"status": "ok", "data": data}), 200
