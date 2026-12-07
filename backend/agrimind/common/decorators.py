"""RBAC decorators and authenticated user loading helpers."""

from functools import wraps

from flask import request
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request

from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.user import User


def get_current_user() -> User:
    """Load the active User for the verified JWT identity (scoped strictly to the current request)."""
    cached = getattr(request, "_agrimind_current_user", None)
    if cached is not None:
        return cached

    identity = get_jwt_identity()
    try:
        user_id = int(identity)
    except (TypeError, ValueError) as exc:
        raise ApiError("Invalid authentication token subject.", status_code=401, code="INVALID_TOKEN") from exc

    user = db.session.get(User, user_id)
    if not user:
        raise ApiError("User account not found.", status_code=401, code="USER_NOT_FOUND")
    if not user.is_active:
        raise ApiError("User account is deactivated.", status_code=403, code="ACCOUNT_DEACTIVATED")

    request._agrimind_current_user = user
    return user


def auth_required(fn):
    """Require a valid JWT access token and an active user account."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request()
        get_current_user()
        return fn(*args, **kwargs)

    return wrapper


def roles_required(*allowed_roles: str):
    """Require an active user whose role is in allowed_roles."""

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            user = get_current_user()
            if user.role not in allowed_roles:
                raise ApiError(
                    "You do not have permission to access this resource.",
                    status_code=403,
                    code="FORBIDDEN_ROLE",
                )
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def permissions_required(*required_perms: str):
    """Require an active user whose role holds all required permissions."""

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            user = get_current_user()
            user_perms = set(user.permissions)
            missing = [perm for perm in required_perms if perm not in user_perms]
            if missing:
                raise ApiError(
                    "Missing required permissions.",
                    status_code=403,
                    code="FORBIDDEN_PERMISSION",
                    details={"missing_permissions": missing},
                )
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def any_permission_required(*allowed_perms: str):
    """Require an active user whose role holds at least one of allowed_perms."""

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            user = get_current_user()
            user_perms = set(user.permissions)
            if not any(perm in user_perms for perm in allowed_perms):
                raise ApiError(
                    "Missing required permissions.",
                    status_code=403,
                    code="FORBIDDEN_PERMISSION",
                    details={"required_any_of": list(allowed_perms)},
                )
            return fn(*args, **kwargs)

        return wrapper

    return decorator
