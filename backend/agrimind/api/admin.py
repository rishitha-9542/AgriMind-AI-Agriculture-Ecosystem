"""Administrative RBAC, user management, and audit log endpoints."""

from flask import Blueprint, jsonify, request

from agrimind.common.constants import ALL_PERMISSIONS
from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.common.pagination import get_pagination_params
from agrimind.schemas.auth_schemas import (
    AdminCreateUserSchema,
    RolePermissionsUpdateSchema,
    UserRoleUpdateSchema,
    UserStatusUpdateSchema,
)
from agrimind.services.admin_service import AdminService
from agrimind.services.audit_service import AuditService
from agrimind.services.rbac_service import RbacService

admin_bp = Blueprint("admin", __name__)

admin_create_user_schema = AdminCreateUserSchema()
user_status_schema = UserStatusUpdateSchema()
user_role_schema = UserRoleUpdateSchema()
role_permissions_schema = RolePermissionsUpdateSchema()


def _parse_bool_arg(name: str):
    raw = request.args.get(name)
    if raw is None or raw == "":
        return None
    return raw.lower() in ("1", "true", "yes")


@admin_bp.get("/users")
@permissions_required("users:read")
def list_users():
    page, per_page = get_pagination_params()
    data = AdminService.list_users(
        page=page,
        per_page=per_page,
        role=request.args.get("role"),
        is_active=_parse_bool_arg("is_active"),
        search=request.args.get("search"),
    )
    return jsonify({"status": "ok", "data": data}), 200


@admin_bp.post("/users")
@permissions_required("users:manage")
def create_user():
    actor = get_current_user()
    payload = admin_create_user_schema.load(request.get_json(silent=True) or {})
    user = AdminService.create_user(actor, payload)
    return jsonify({"status": "ok", "data": user}), 201


@admin_bp.patch("/users/<int:user_id>/status")
@permissions_required("users:manage")
def update_user_status(user_id: int):
    actor = get_current_user()
    payload = user_status_schema.load(request.get_json(silent=True) or {})
    user = AdminService.update_user_status(actor, user_id, payload["is_active"], payload.get("reason"))
    return jsonify({"status": "ok", "data": user}), 200


@admin_bp.patch("/users/<int:user_id>/role")
@permissions_required("users:manage")
def update_user_role(user_id: int):
    actor = get_current_user()
    payload = user_role_schema.load(request.get_json(silent=True) or {})
    user = AdminService.update_user_role(actor, user_id, payload["role"])
    return jsonify({"status": "ok", "data": user}), 200


@admin_bp.get("/roles")
@permissions_required("roles:read")
def list_roles():
    roles = RbacService.list_roles()
    return jsonify({"status": "ok", "data": {"roles": roles, "all_permissions": ALL_PERMISSIONS}}), 200


@admin_bp.put("/roles/<int:role_id>/permissions")
@permissions_required("roles:manage")
def update_role_permissions(role_id: int):
    actor = get_current_user()
    payload = role_permissions_schema.load(request.get_json(silent=True) or {})
    role = RbacService.update_role_permissions(actor, role_id, payload["permissions"])
    return jsonify({"status": "ok", "data": role}), 200


@admin_bp.get("/audit-logs")
@permissions_required("audit:read")
def list_audit_logs():
    page, per_page = get_pagination_params(default_per_page=25)
    actor_id_raw = request.args.get("actor_user_id")
    actor_user_id = int(actor_id_raw) if actor_id_raw and actor_id_raw.isdigit() else None
    data = AuditService.list_logs(
        page=page,
        per_page=per_page,
        actor_user_id=actor_user_id,
        action=request.args.get("action"),
        entity_type=request.args.get("entity_type"),
        status=request.args.get("status"),
        search=request.args.get("search"),
    )
    return jsonify({"status": "ok", "data": data}), 200
