"""Repository layer for AuditLog queries and persistence."""

from agrimind.extensions import db
from agrimind.models.user import AuditLog


class AuditRepository:
    @staticmethod
    def create(
        action: str,
        entity_type: str,
        entity_id: str | int | None = None,
        actor_user_id: int | None = None,
        actor_email: str | None = None,
        status: str = "success",
        details: dict | None = None,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> AuditLog:
        entry = AuditLog(
            actor_user_id=actor_user_id,
            actor_email=actor_email,
            action=action,
            entity_type=entity_type,
            entity_id=str(entity_id) if entity_id is not None else None,
            status=status,
            details_json=details or {},
            ip_address=ip_address,
            user_agent=user_agent[:255] if user_agent else None,
        )
        db.session.add(entry)
        return entry

    @staticmethod
    def list_filtered_query(
        actor_user_id: int | None = None,
        action: str | None = None,
        entity_type: str | None = None,
        status: str | None = None,
        search: str | None = None,
    ):
        query = AuditLog.query
        if actor_user_id is not None:
            query = query.filter(AuditLog.actor_user_id == actor_user_id)
        if action:
            query = query.filter(AuditLog.action.ilike(f"%{action.strip()}%"))
        if entity_type:
            query = query.filter(AuditLog.entity_type == entity_type.strip())
        if status:
            query = query.filter(AuditLog.status == status.strip())
        if search:
            term = f"%{search.strip()}%"
            query = query.filter(
                db.or_(
                    AuditLog.actor_email.ilike(term),
                    AuditLog.action.ilike(term),
                    AuditLog.entity_type.ilike(term),
                )
            )
        return query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
