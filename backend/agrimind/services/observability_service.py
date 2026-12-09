"""Phase 9 System Observability, OpenAPI Discovery & Audit Integrity Service."""

from __future__ import annotations

from flask import current_app

from agrimind.common.audit_integrity import build_hash_chain, compute_merkle_root, verify_hash_chain
from agrimind.common.openapi_generator import build_openapi_spec
from agrimind.common.query_profiler import QueryProfilerBuffer
from agrimind.models.user import AuditLog

_GLOBAL_PROFILER = QueryProfilerBuffer(slow_threshold_ms=100.0, capacity=500)


class ObservabilityService:
    @staticmethod
    def get_profiler() -> QueryProfilerBuffer:
        return _GLOBAL_PROFILER

    @staticmethod
    def get_openapi_document() -> dict:
        return build_openapi_spec(current_app)

    @staticmethod
    def get_audit_merkle_verification(limit: int = 200) -> dict:
        logs = (
            AuditLog.query.order_by(AuditLog.id.asc())
            .limit(max(1, min(1000, int(limit))))
            .all()
        )
        records = [
            {
                "id": l.id,
                "action": l.action,
                "entity_type": l.entity_type,
                "entity_id": l.entity_id,
                "actor_user_id": l.actor_user_id,
                "created_at": l.created_at.isoformat() if l.created_at else None,
            }
            for l in logs
        ]
        chain = build_hash_chain(records)
        verification = verify_hash_chain(chain)
        merkle_root = compute_merkle_root([node["entry_hash"] for node in chain])
        return {
            "records_sealed": len(records),
            "merkle_root_sha256": merkle_root,
            "chain_verification": verification,
        }
