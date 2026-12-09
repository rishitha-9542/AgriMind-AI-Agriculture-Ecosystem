"""Phase 10 Enterprise Privacy Consent, Scoped API Keys & PII Vault Service."""

from __future__ import annotations

from datetime import timedelta
import hashlib
import secrets

from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.base import utcnow
from agrimind.models.security_compliance import DataConsentRecord, ScopedApiKey
from agrimind.models.user import User
from agrimind.services.audit_service import AuditService


class SecurityComplianceService:
    @staticmethod
    def record_consent(user: User, payload: dict) -> dict:
        rec = DataConsentRecord(
            user_id=user.id,
            farm_id=payload.get("farm_id"),
            purpose_code=payload["purpose_code"].strip(),
            recipient_party=payload["recipient_party"].strip(),
            granted=True,
            granted_at=utcnow(),
            retention_days=max(30, int(payload.get("retention_days", 365))),
        )
        db.session.add(rec)
        db.session.flush()
        AuditService.log("privacy.consent_granted", "data_consent_record", rec.id, actor=user, details={"purpose": rec.purpose_code})
        db.session.commit()
        return rec.to_dict()

    @staticmethod
    def revoke_consent(user: User, consent_id: int) -> dict:
        rec = db.session.get(DataConsentRecord, consent_id)
        if not rec or (rec.user_id != user.id and user.role != "admin"):
            raise ApiError("Consent record not found.", status_code=404, code="CONSENT_NOT_FOUND")
        rec.granted = False
        rec.revoked_at = utcnow()
        AuditService.log("privacy.consent_revoked", "data_consent_record", rec.id, actor=user, details={"purpose": rec.purpose_code})
        db.session.commit()
        return rec.to_dict()

    @staticmethod
    def list_consents(user: User) -> list[dict]:
        query = DataConsentRecord.query.order_by(DataConsentRecord.id.desc())
        if user.role != "admin":
            query = query.filter(DataConsentRecord.user_id == user.id)
        return [c.to_dict() for c in query.all()]

    @staticmethod
    def issue_api_key(user: User, payload: dict) -> dict:
        requested_scopes = list(payload.get("scopes") or [])
        if not requested_scopes:
            raise ApiError("At least one permission scope is required.", status_code=400, code="EMPTY_SCOPES")
        user_perms = set(user.permissions)
        disallowed = [s for s in requested_scopes if s not in user_perms]
        if disallowed:
            raise ApiError(f"Cannot issue scopes not held by user: {disallowed}", status_code=403, code="SCOPE_ESCALATION_DENIED")

        raw_token = "agm_live_" + secrets.token_urlsafe(24)
        key_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        ttl_days = max(1, min(365, int(payload.get("ttl_days", 90))))

        rec = ScopedApiKey(
            owner_user_id=user.id,
            key_prefix=raw_token[:14],
            key_sha256=key_hash,
            label=payload["label"].strip(),
            scopes_json=sorted(set(requested_scopes)),
            expires_at=utcnow() + timedelta(days=ttl_days),
        )
        db.session.add(rec)
        db.session.flush()
        AuditService.log("security.api_key_issued", "scoped_api_key", rec.id, actor=user, details={"prefix": rec.key_prefix})
        db.session.commit()
        out = rec.to_dict()
        out["raw_token_once"] = raw_token
        return out

    @staticmethod
    def list_api_keys(user: User) -> list[dict]:
        query = ScopedApiKey.query.order_by(ScopedApiKey.id.desc())
        if user.role != "admin":
            query = query.filter(ScopedApiKey.owner_user_id == user.id)
        return [k.to_dict() for k in query.all()]

    @staticmethod
    def revoke_api_key(user: User, key_id: int) -> dict:
        rec = db.session.get(ScopedApiKey, key_id)
        if not rec or (rec.owner_user_id != user.id and user.role != "admin"):
            raise ApiError("API key not found.", status_code=404, code="KEY_NOT_FOUND")
        rec.is_active = False
        AuditService.log("security.api_key_revoked", "scoped_api_key", rec.id, actor=user, details={"prefix": rec.key_prefix})
        db.session.commit()
        return rec.to_dict()
