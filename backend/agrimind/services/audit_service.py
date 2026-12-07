"""Audit logging service for security, RBAC, profile, and domain events."""

from flask import has_request_context, request

from agrimind.common.pagination import paginate_query
from agrimind.models.user import User
from agrimind.repositories.audit_repository import AuditRepository


class AuditService:
    @staticmethod
    def _request_meta() -> tuple[str | None, str | None]:
        if not has_request_context():
            return None, None
        forwarded = request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
        ip = forwarded or request.remote_addr
        ua = request.headers.get("User-Agent")
        return ip, ua

    @classmethod
    def log(
        cls,
        action: str,
        entity_type: str,
        entity_id: str | int | None = None,
        actor: User | None = None,
        actor_email: str | None = None,
        status: str = "success",
        details: dict | None = None,
    ):
        ip, ua = cls._request_meta()
        return AuditRepository.create(
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            actor_user_id=actor.id if actor else None,
            actor_email=actor.email if actor else actor_email,
            status=status,
            details=details,
            ip_address=ip,
            user_agent=ua,
        )

    @staticmethod
    def list_logs(
        page: int,
        per_page: int,
        actor_user_id: int | None = None,
        action: str | None = None,
        entity_type: str | None = None,
        status: str | None = None,
        search: str | None = None,
    ) -> dict:
        query = AuditRepository.list_filtered_query(
            actor_user_id=actor_user_id,
            action=action,
            entity_type=entity_type,
            status=status,
            search=search,
        )
        return paginate_query(query, lambda item: item.to_dict(), page, per_page)
