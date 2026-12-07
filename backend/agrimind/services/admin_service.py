"""Administrative user lifecycle and role assignment service."""

from agrimind.common.errors import ApiError
from agrimind.common.pagination import paginate_query
from agrimind.common.security import hash_password
from agrimind.extensions import db
from agrimind.models.user import Role, User
from agrimind.repositories.user_repository import RoleRepository, TokenRepository, UserRepository
from agrimind.services.audit_service import AuditService
from agrimind.services.rbac_service import RbacService


class AdminService:
    @staticmethod
    def list_users(page: int, per_page: int, role: str | None = None, is_active: bool | None = None, search: str | None = None) -> dict:
        query = UserRepository.list_filtered_query(role=role, is_active=is_active, search=search)
        return paginate_query(query, lambda item: item.to_dict(include_profile=True), page, per_page)

    @staticmethod
    def create_user(actor: User, data: dict) -> dict:
        RbacService.ensure_default_roles()
        email = data["email"].strip().lower()
        if UserRepository.get_by_email(email):
            raise ApiError("An account with this email already exists.", status_code=409, code="EMAIL_EXISTS")

        role = RoleRepository.get_by_name(data["role"])
        if not role:
            raise ApiError("Requested role does not exist.", status_code=400, code="INVALID_ROLE")

        user = UserRepository.create_user(
            full_name=data["full_name"],
            email=email,
            password_hash=hash_password(data["password"]),
            role=role,
            is_active=data.get("is_active", True),
            phone=data.get("phone"),
        )
        db.session.flush()

        AuditService.log(
            action="user.create",
            entity_type="user",
            entity_id=user.id,
            actor=actor,
            details={"created_email": user.email, "role": user.role, "is_active": user.is_active},
        )
        db.session.commit()
        return user.to_dict(include_profile=True)

    @staticmethod
    def update_user_status(actor: User, target_user_id: int, is_active: bool, reason: str | None = None) -> dict:
        target = UserRepository.get_by_id(target_user_id)
        if not target:
            raise ApiError("User not found.", status_code=404, code="USER_NOT_FOUND")
        if target.id == actor.id and not is_active:
            raise ApiError("Administrators cannot deactivate their own account.", status_code=400, code="SELF_DEACTIVATION_BLOCKED")

        previous = target.is_active
        target.is_active = is_active
        if not is_active:
            TokenRepository.revoke_all_for_user(target.id)

        AuditService.log(
            action="user.status_change",
            entity_type="user",
            entity_id=target.id,
            actor=actor,
            details={
                "target_email": target.email,
                "previous_is_active": previous,
                "new_is_active": is_active,
                "reason": reason,
            },
        )
        db.session.commit()
        return target.to_dict(include_profile=True)

    @staticmethod
    def update_user_role(actor: User, target_user_id: int, role_name: str) -> dict:
        RbacService.ensure_default_roles()
        target = UserRepository.get_by_id(target_user_id)
        if not target:
            raise ApiError("User not found.", status_code=404, code="USER_NOT_FOUND")

        new_role = RoleRepository.get_by_name(role_name)
        if not new_role:
            raise ApiError("Role not found.", status_code=404, code="ROLE_NOT_FOUND")

        previous_role = target.role
        if target.id == actor.id and previous_role == "admin" and new_role.name != "admin":
            active_admins = (
                User.query.join(Role, User.role_id == Role.id)
                .filter(Role.name == "admin", User.is_active.is_(True))
                .count()
            )
            if active_admins <= 1:
                raise ApiError(
                    "Cannot remove admin role from the last active administrator.",
                    status_code=400,
                    code="LAST_ADMIN_PROTECTION",
                )

        target.role_obj = new_role
        AuditService.log(
            action="user.role_change",
            entity_type="user",
            entity_id=target.id,
            actor=actor,
            details={
                "target_email": target.email,
                "previous_role": previous_role,
                "new_role": new_role.name,
            },
        )
        db.session.commit()
        return target.to_dict(include_profile=True)
