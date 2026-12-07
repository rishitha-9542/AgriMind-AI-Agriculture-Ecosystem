"""User, Role, Profile, Token, and Audit Log ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin, utcnow


class Role(TimestampMixin, db.Model):
    """Role definition with granular permissions list."""

    __tablename__ = "roles"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    name = db.Column(db.String(50), unique=True, nullable=False, index=True)
    display_name = db.Column(db.String(80), nullable=False)
    description = db.Column(db.String(255), nullable=True)
    permissions_json = db.Column(db.JSON, nullable=False, default=list)

    users = db.relationship("User", back_populates="role_obj", lazy="dynamic")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "display_name": self.display_name,
            "description": self.description,
            "permissions": list(self.permissions_json or []),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class User(TimestampMixin, db.Model):
    """Registered platform user with role-based access control."""

    __tablename__ = "users"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    role_id = db.Column(BIGINT_PK, db.ForeignKey("roles.id", ondelete="RESTRICT"), nullable=False, index=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    is_verified = db.Column(db.Boolean, nullable=False, default=False)
    last_login_at = db.Column(db.DateTime, nullable=True)

    role_obj = db.relationship("Role", back_populates="users")
    profile = db.relationship(
        "UserProfile",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    refresh_tokens = db.relationship(
        "RefreshToken",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    password_reset_tokens = db.relationship(
        "PasswordResetToken",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    owned_farms = db.relationship(
        "Farm",
        foreign_keys="Farm.owner_id",
        back_populates="owner",
        lazy="dynamic",
    )
    assigned_farms = db.relationship(
        "Farm",
        foreign_keys="Farm.assigned_officer_id",
        back_populates="assigned_officer",
        lazy="dynamic",
    )

    @property
    def role(self) -> str:
        return self.role_obj.name if self.role_obj else ""

    @property
    def permissions(self) -> list[str]:
        return list(self.role_obj.permissions_json or []) if self.role_obj else []

    def to_dict(self, include_profile: bool = False) -> dict:
        data = {
            "id": self.id,
            "full_name": self.full_name,
            "email": self.email,
            "role": self.role,
            "role_display_name": self.role_obj.display_name if self.role_obj else None,
            "permissions": self.permissions,
            "is_active": self.is_active,
            "is_verified": self.is_verified,
            "last_login_at": self.last_login_at.isoformat() if self.last_login_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_profile:
            data["profile"] = self.profile.to_dict() if self.profile else None
        return data


class UserProfile(TimestampMixin, db.Model):
    """Extended contact, location, image, and settings profile for a user."""

    __tablename__ = "user_profiles"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    user_id = db.Column(
        BIGINT_PK,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    phone = db.Column(db.String(30), nullable=True)
    alternate_phone = db.Column(db.String(30), nullable=True)
    address_line1 = db.Column(db.String(255), nullable=True)
    address_line2 = db.Column(db.String(255), nullable=True)
    city = db.Column(db.String(100), nullable=True)
    district = db.Column(db.String(100), nullable=True)
    state = db.Column(db.String(100), nullable=True)
    postal_code = db.Column(db.String(20), nullable=True)
    country = db.Column(db.String(100), nullable=False, default="India")
    profile_image_path = db.Column(db.String(500), nullable=True)
    bio = db.Column(db.Text, nullable=True)
    preferred_language = db.Column(db.String(20), nullable=False, default="en")
    notification_preferences_json = db.Column(
        db.JSON,
        nullable=False,
        default=lambda: {"email_alerts": True, "in_app_alerts": True},
    )

    user = db.relationship("User", back_populates="profile")

    def to_dict(self) -> dict:
        image_url = f"/api/v1/profile/image/{self.profile_image_path}" if self.profile_image_path else None
        return {
            "id": self.id,
            "user_id": self.user_id,
            "phone": self.phone,
            "alternate_phone": self.alternate_phone,
            "address_line1": self.address_line1,
            "address_line2": self.address_line2,
            "city": self.city,
            "district": self.district,
            "state": self.state,
            "postal_code": self.postal_code,
            "country": self.country,
            "profile_image_url": image_url,
            "bio": self.bio,
            "preferred_language": self.preferred_language,
            "notification_preferences": self.notification_preferences_json or {},
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class RefreshToken(db.Model):
    """Persisted JWT refresh tokens supporting rotation and explicit revocation."""

    __tablename__ = "refresh_tokens"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    user_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    jti = db.Column(db.String(64), unique=True, nullable=False, index=True)
    expires_at = db.Column(db.DateTime, nullable=False, index=True)
    revoked_at = db.Column(db.DateTime, nullable=True)
    ip_address = db.Column(db.String(45), nullable=True)
    user_agent = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    user = db.relationship("User", back_populates="refresh_tokens")

    @property
    def is_revoked(self) -> bool:
        return self.revoked_at is not None


class PasswordResetToken(db.Model):
    """Hashed single-use password reset token with expiration."""

    __tablename__ = "password_reset_tokens"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    user_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash = db.Column(db.String(64), unique=True, nullable=False, index=True)
    expires_at = db.Column(db.DateTime, nullable=False)
    used_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    user = db.relationship("User", back_populates="password_reset_tokens")


class AuditLog(db.Model):
    """Immutable audit trail for security, role, profile, and domain actions."""

    __tablename__ = "audit_logs"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    actor_user_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    actor_email = db.Column(db.String(255), nullable=True)
    action = db.Column(db.String(100), nullable=False, index=True)
    entity_type = db.Column(db.String(64), nullable=False, index=True)
    entity_id = db.Column(db.String(64), nullable=True)
    status = db.Column(db.String(20), nullable=False, default="success")
    details_json = db.Column(db.JSON, nullable=True)
    ip_address = db.Column(db.String(45), nullable=True)
    user_agent = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)

    actor = db.relationship("User", foreign_keys=[actor_user_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "actor_user_id": self.actor_user_id,
            "actor_email": self.actor_email,
            "actor_name": self.actor.full_name if self.actor else None,
            "action": self.action,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "status": self.status,
            "details": self.details_json or {},
            "ip_address": self.ip_address,
            "user_agent": self.user_agent,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
