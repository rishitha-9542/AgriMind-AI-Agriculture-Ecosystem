"""Shared query scoping helper for farm-linked domain repositories."""

from sqlalchemy import or_

from agrimind.models.farm import Farm


def apply_farm_scope(query, model_cls, user_id: int, permissions: set[str]):
    """Restrict a Farm-joined query to rows visible under the user's RBAC permissions."""
    if "farms:read_all" in permissions or "plots:read_all" in permissions:
        return query
    clauses = []
    if "farms:read_own" in permissions or "plots:read_own" in permissions:
        clauses.append(Farm.owner_id == user_id)
    if "farms:read_assigned" in permissions or "plots:read_assigned" in permissions:
        clauses.append(Farm.assigned_officer_id == user_id)
    if clauses:
        return query.filter(or_(*clauses))
    return query.filter(model_cls.id == -1)
