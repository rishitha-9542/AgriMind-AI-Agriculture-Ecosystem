"""Role and permission management service."""

from agrimind.common.constants import ALL_PERMISSIONS, ROLE_DEFINITIONS
from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.user import Role, User
from agrimind.repositories.user_repository import RoleRepository
from agrimind.services.audit_service import AuditService


class RbacService:
    @staticmethod
    def ensure_default_roles() -> None:
        """Idempotently seed the standard AgriMind roles if missing."""
        created = False
        for name, cfg in ROLE_DEFINITIONS.items():
            if not RoleRepository.get_by_name(name):
                role = Role(
                    name=name,
                    display_name=cfg["display_name"],
                    description=cfg["description"],
                    permissions_json=list(cfg["permissions"]),
                )
                db.session.add(role)
                created = True
        if created:
            db.session.commit()

    @staticmethod
    def list_roles() -> list[dict]:
        RbacService.ensure_default_roles()
        return [role.to_dict() for role in RoleRepository.list_all()]

    @staticmethod
    def update_role_permissions(actor: User, role_id: int, permissions: list[str]) -> dict:
        role = RoleRepository.get_by_id(role_id)
        if not role:
            raise ApiError("Role not found.", status_code=404, code="ROLE_NOT_FOUND")

        cleaned = sorted(set(permissions))
        invalid = [perm for perm in cleaned if perm not in ALL_PERMISSIONS]
        if invalid:
            raise ApiError(
                "One or more permissions are invalid.",
                status_code=400,
                code="INVALID_PERMISSIONS",
                details={"invalid_permissions": invalid, "allowed_permissions": ALL_PERMISSIONS},
            )

        previous = list(role.permissions_json or [])
        role.permissions_json = cleaned
        AuditService.log(
            action="role.permissions_update",
            entity_type="role",
            entity_id=role.id,
            actor=actor,
            details={
                "role": role.name,
                "previous_permissions": previous,
                "new_permissions": cleaned,
            },
        )
        db.session.commit()
        return role.to_dict()
