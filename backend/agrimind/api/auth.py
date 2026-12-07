"""Authentication API endpoints."""

from flask import Blueprint, jsonify, request
from flask_jwt_extended import decode_token, get_jwt, get_jwt_identity, jwt_required

from agrimind.common.decorators import auth_required, get_current_user
from agrimind.schemas.auth_schemas import (
    ChangePasswordSchema,
    ForgotPasswordSchema,
    LoginSchema,
    RegisterSchema,
    ResetPasswordSchema,
)
from agrimind.services.auth_service import AuthService

auth_bp = Blueprint("auth", __name__)

register_schema = RegisterSchema()
login_schema = LoginSchema()
forgot_schema = ForgotPasswordSchema()
reset_schema = ResetPasswordSchema()
change_password_schema = ChangePasswordSchema()


@auth_bp.post("/register")
def register():
    payload = register_schema.load(request.get_json(silent=True) or {})
    result = AuthService.register(payload)
    return jsonify({"status": "ok", "data": result}), 201


@auth_bp.post("/login")
def login():
    payload = login_schema.load(request.get_json(silent=True) or {})
    result = AuthService.login(payload)
    return jsonify({"status": "ok", "data": result}), 200


@auth_bp.post("/refresh")
@jwt_required(refresh=True)
def refresh():
    user_id = int(get_jwt_identity())
    jti = get_jwt()["jti"]
    result = AuthService.refresh(user_id=user_id, jti=jti)
    return jsonify({"status": "ok", "data": result}), 200


@auth_bp.post("/logout")
@auth_required
def logout():
    user = get_current_user()
    body = request.get_json(silent=True) or {}
    refresh_jti = None
    raw_refresh = body.get("refresh_token")
    if raw_refresh:
        try:
            decoded = decode_token(raw_refresh)
            refresh_jti = decoded.get("jti")
        except Exception:
            refresh_jti = None
    AuthService.logout(user=user, refresh_jti=refresh_jti)
    return jsonify({"status": "ok", "message": "Logged out successfully."}), 200


@auth_bp.post("/forgot-password")
def forgot_password():
    payload = forgot_schema.load(request.get_json(silent=True) or {})
    result = AuthService.forgot_password(payload["email"])
    return jsonify({"status": "ok", "data": result}), 200


@auth_bp.post("/reset-password")
def reset_password():
    payload = reset_schema.load(request.get_json(silent=True) or {})
    AuthService.reset_password(payload["token"], payload["new_password"])
    return jsonify({"status": "ok", "message": "Password has been reset successfully."}), 200


@auth_bp.post("/change-password")
@auth_required
def change_password():
    user = get_current_user()
    payload = change_password_schema.load(request.get_json(silent=True) or {})
    AuthService.change_password(user, payload["current_password"], payload["new_password"])
    return jsonify({"status": "ok", "message": "Password updated successfully."}), 200


@auth_bp.get("/me")
@auth_required
def me():
    user = get_current_user()
    return jsonify({"status": "ok", "data": user.to_dict(include_profile=True)}), 200
