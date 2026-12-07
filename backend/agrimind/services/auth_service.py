"""Authentication, JWT lifecycle, and password reset service."""

from datetime import timedelta

from flask import current_app, request
from flask_jwt_extended import create_access_token, create_refresh_token, decode_token

from agrimind.common.constants import SELF_REGISTER_ROLES
from agrimind.common.errors import ApiError
from agrimind.common.security import (
    generate_reset_token,
    hash_password,
    hash_reset_token,
    verify_password,
)
from agrimind.extensions import db
from agrimind.models.base import utcnow
from agrimind.models.user import User
from agrimind.repositories.user_repository import RoleRepository, TokenRepository, UserRepository
from agrimind.services.audit_service import AuditService
from agrimind.services.rbac_service import RbacService


class AuthService:
    @staticmethod
    def _issue_tokens(user: User) -> dict:
        additional_claims = {"role": user.role}
        access_token = create_access_token(identity=str(user.id), additional_claims=additional_claims)
        refresh_token = create_refresh_token(identity=str(user.id), additional_claims=additional_claims)

        decoded = decode_token(refresh_token)
        expires_at = utcnow() + current_app.config["JWT_REFRESH_TOKEN_EXPIRES"]
        ip = request.remote_addr if request else None
        ua = request.headers.get("User-Agent") if request else None

        TokenRepository.save_refresh_token(
            user_id=user.id,
            jti=decoded["jti"],
            expires_at=expires_at,
            ip_address=ip,
            user_agent=ua,
        )
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "Bearer",
        }

    @classmethod
    def register(cls, data: dict) -> dict:
        RbacService.ensure_default_roles()
        email = data["email"].strip().lower()
        if UserRepository.get_by_email(email):
            raise ApiError("An account with this email already exists.", status_code=409, code="EMAIL_EXISTS")

        requested_role = data.get("role", "farmer")
        if requested_role not in SELF_REGISTER_ROLES:
            raise ApiError("Self-registration is not permitted for this role.", status_code=403, code="ROLE_NOT_ALLOWED")

        role = RoleRepository.get_by_name(requested_role)
        if not role:
            raise ApiError("Requested role is unavailable.", status_code=400, code="INVALID_ROLE")

        user = UserRepository.create_user(
            full_name=data["full_name"],
            email=email,
            password_hash=hash_password(data["password"]),
            role=role,
            is_active=True,
            phone=data.get("phone"),
            district=data.get("district"),
            state=data.get("state"),
        )
        db.session.flush()

        tokens = cls._issue_tokens(user)
        AuditService.log(
            action="auth.register",
            entity_type="user",
            entity_id=user.id,
            actor=user,
            details={"role": user.role},
        )
        db.session.commit()
        return {"user": user.to_dict(include_profile=True), **tokens}

    @classmethod
    def login(cls, data: dict) -> dict:
        email = data["email"].strip().lower()
        password = data["password"]

        user = UserRepository.get_by_email(email)
        if not user or not verify_password(password, user.password_hash):
            AuditService.log(
                action="auth.login_failed",
                entity_type="user",
                entity_id=user.id if user else None,
                actor_email=email,
                status="failed",
                details={"reason": "invalid_credentials"},
            )
            db.session.commit()
            raise ApiError("Invalid email or password.", status_code=401, code="INVALID_CREDENTIALS")

        if not user.is_active:
            AuditService.log(
                action="auth.login_blocked",
                entity_type="user",
                entity_id=user.id,
                actor=user,
                status="failed",
                details={"reason": "account_deactivated"},
            )
            db.session.commit()
            raise ApiError(
                "Your account has been deactivated. Contact an administrator.",
                status_code=403,
                code="ACCOUNT_DEACTIVATED",
            )

        user.last_login_at = utcnow()
        tokens = cls._issue_tokens(user)
        AuditService.log(
            action="auth.login",
            entity_type="user",
            entity_id=user.id,
            actor=user,
            details={"role": user.role},
        )
        db.session.commit()
        return {"user": user.to_dict(include_profile=True), **tokens}

    @classmethod
    def refresh(cls, user_id: int, jti: str) -> dict:
        token_record = TokenRepository.get_refresh_token_by_jti(jti)
        if not token_record or token_record.is_revoked or token_record.expires_at < utcnow():
            raise ApiError("Refresh token is invalid or expired.", status_code=401, code="INVALID_REFRESH_TOKEN")

        user = UserRepository.get_by_id(user_id)
        if not user or not user.is_active:
            raise ApiError("Account is unavailable or deactivated.", status_code=403, code="ACCOUNT_DEACTIVATED")

        # Rotate refresh token for stronger security
        token_record.revoked_at = utcnow()
        tokens = cls._issue_tokens(user)
        db.session.commit()
        return {"user": user.to_dict(include_profile=True), **tokens}

    @staticmethod
    def logout(user: User, refresh_jti: str | None = None) -> None:
        if refresh_jti:
            token_record = TokenRepository.get_refresh_token_by_jti(refresh_jti)
            if token_record and token_record.user_id == user.id and not token_record.is_revoked:
                token_record.revoked_at = utcnow()
        else:
            TokenRepository.revoke_all_for_user(user.id)

        AuditService.log(
            action="auth.logout",
            entity_type="user",
            entity_id=user.id,
            actor=user,
        )
        db.session.commit()

    @staticmethod
    def forgot_password(email: str) -> dict:
        normalized = email.strip().lower()
        user = UserRepository.get_by_email(normalized)

        response = {
            "message": "If an account exists for that email, password reset instructions have been generated.",
        }

        if not user or not user.is_active:
            return response

        raw_token, token_hash = generate_reset_token()
        expires_at = utcnow() + timedelta(minutes=30)
        TokenRepository.create_reset_token(user_id=user.id, token_hash=token_hash, expires_at=expires_at)

        AuditService.log(
            action="auth.password_reset_requested",
            entity_type="user",
            entity_id=user.id,
            actor=user,
        )
        db.session.commit()

        # No external email APIs: expose token only in local DEBUG/TESTING mode for offline workflows.
        if current_app.config.get("DEBUG") or current_app.config.get("TESTING"):
            response["local_reset_token"] = raw_token
            response["expires_in_minutes"] = 30
        return response

    @staticmethod
    def reset_password(raw_token: str, new_password: str) -> None:
        token_hash = hash_reset_token(raw_token.strip())
        reset_record = TokenRepository.get_reset_token_by_hash(token_hash)

        if not reset_record or reset_record.used_at is not None or reset_record.expires_at < utcnow():
            raise ApiError("Reset token is invalid or has expired.", status_code=400, code="INVALID_RESET_TOKEN")

        user = UserRepository.get_by_id(reset_record.user_id)
        if not user or not user.is_active:
            raise ApiError("User account is unavailable.", status_code=403, code="ACCOUNT_DEACTIVATED")

        user.password_hash = hash_password(new_password)
        reset_record.used_at = utcnow()
        TokenRepository.revoke_all_for_user(user.id)

        AuditService.log(
            action="auth.password_reset",
            entity_type="user",
            entity_id=user.id,
            actor=user,
        )
        db.session.commit()

    @staticmethod
    def change_password(user: User, current_password: str, new_password: str) -> None:
        if not verify_password(current_password, user.password_hash):
            raise ApiError("Current password is incorrect.", status_code=400, code="INVALID_CURRENT_PASSWORD")

        user.password_hash = hash_password(new_password)
        TokenRepository.revoke_all_for_user(user.id)

        AuditService.log(
            action="auth.password_change",
            entity_type="user",
            entity_id=user.id,
            actor=user,
        )
        db.session.commit()
