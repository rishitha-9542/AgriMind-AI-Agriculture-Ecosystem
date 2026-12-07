"""Repository layer for Role, User, UserProfile, and token persistence."""

from sqlalchemy import or_

from agrimind.extensions import db
from agrimind.models.base import utcnow
from agrimind.models.user import PasswordResetToken, RefreshToken, Role, User, UserProfile


class RoleRepository:
    @staticmethod
    def get_by_name(name: str) -> Role | None:
        return Role.query.filter_by(name=name).first()

    @staticmethod
    def get_by_id(role_id: int) -> Role | None:
        return db.session.get(Role, role_id)

    @staticmethod
    def list_all() -> list[Role]:
        return Role.query.order_by(Role.id.asc()).all()


class UserRepository:
    @staticmethod
    def get_by_id(user_id: int) -> User | None:
        return db.session.get(User, user_id)

    @staticmethod
    def get_by_email(email: str) -> User | None:
        return User.query.filter(db.func.lower(User.email) == email.strip().lower()).first()

    @staticmethod
    def list_filtered_query(role: str | None = None, is_active: bool | None = None, search: str | None = None):
        query = User.query.join(Role, User.role_id == Role.id)
        if role:
            query = query.filter(Role.name == role)
        if is_active is not None:
            query = query.filter(User.is_active.is_(is_active))
        if search:
            term = f"%{search.strip()}%"
            query = query.filter(or_(User.full_name.ilike(term), User.email.ilike(term)))
        return query.order_by(User.created_at.desc(), User.id.desc())

    @staticmethod
    def create_user(
        full_name: str,
        email: str,
        password_hash: str,
        role: Role,
        is_active: bool = True,
        phone: str | None = None,
        district: str | None = None,
        state: str | None = None,
    ) -> User:
        user = User(
            full_name=full_name.strip(),
            email=email.strip().lower(),
            password_hash=password_hash,
            role_obj=role,
            is_active=is_active,
        )
        profile = UserProfile(
            user=user,
            phone=phone,
            district=district,
            state=state,
        )
        db.session.add(user)
        db.session.add(profile)
        return user


class TokenRepository:
    @staticmethod
    def save_refresh_token(user_id: int, jti: str, expires_at, ip_address: str | None, user_agent: str | None):
        token = RefreshToken(
            user_id=user_id,
            jti=jti,
            expires_at=expires_at,
            ip_address=ip_address,
            user_agent=user_agent[:255] if user_agent else None,
        )
        db.session.add(token)
        return token

    @staticmethod
    def get_refresh_token_by_jti(jti: str) -> RefreshToken | None:
        return RefreshToken.query.filter_by(jti=jti).first()

    @staticmethod
    def revoke_all_for_user(user_id: int) -> None:
        now = utcnow()
        RefreshToken.query.filter(
            RefreshToken.user_id == user_id,
            RefreshToken.revoked_at.is_(None),
        ).update({"revoked_at": now}, synchronize_session=False)

    @staticmethod
    def create_reset_token(user_id: int, token_hash: str, expires_at) -> PasswordResetToken:
        token = PasswordResetToken(user_id=user_id, token_hash=token_hash, expires_at=expires_at)
        db.session.add(token)
        return token

    @staticmethod
    def get_reset_token_by_hash(token_hash: str) -> PasswordResetToken | None:
        return PasswordResetToken.query.filter_by(token_hash=token_hash).first()
