"""Phase 10 Enterprise Privacy Consent (DPDP), Scoped API Keys & Security Audit ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class DataConsentRecord(TimestampMixin, db.Model):
    """Granular farmer/user data-sharing consent ledger (DPDP / GDPR compliance)."""

    __tablename__ = "data_consent_records"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    user_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=True, index=True)
    purpose_code = db.Column(db.String(60), nullable=False, index=True)
    recipient_party = db.Column(db.String(120), nullable=False)
    granted = db.Column(db.Boolean, nullable=False, default=True)
    granted_at = db.Column(db.DateTime, nullable=False)
    revoked_at = db.Column(db.DateTime, nullable=True)
    retention_days = db.Column(db.Integer, nullable=False, default=365)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "farm_id": self.farm_id,
            "purpose_code": self.purpose_code,
            "recipient_party": self.recipient_party,
            "granted": self.granted,
            "granted_at": self.granted_at.isoformat() if self.granted_at else None,
            "revoked_at": self.revoked_at.isoformat() if self.revoked_at else None,
            "retention_days": self.retention_days,
        }


class ScopedApiKey(TimestampMixin, db.Model):
    """Hashed machine-to-machine API key with permission scope & expiry."""

    __tablename__ = "scoped_api_keys"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    owner_user_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    key_prefix = db.Column(db.String(20), nullable=False, index=True)
    key_sha256 = db.Column(db.String(64), unique=True, nullable=False)
    label = db.Column(db.String(100), nullable=False)
    scopes_json = db.Column(db.JSON, nullable=False, default=list)
    expires_at = db.Column(db.DateTime, nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "owner_user_id": self.owner_user_id,
            "key_prefix": self.key_prefix,
            "label": self.label,
            "scopes": self.scopes_json or [],
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "is_active": self.is_active,
        }
