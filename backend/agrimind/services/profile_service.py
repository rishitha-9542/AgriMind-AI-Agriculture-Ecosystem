"""User profile management and activity history service."""

from agrimind.common.pagination import paginate_query
from agrimind.common.security import save_profile_image
from agrimind.extensions import db
from agrimind.models.user import User, UserProfile
from agrimind.repositories.audit_repository import AuditRepository
from agrimind.services.audit_service import AuditService


class ProfileService:
    @staticmethod
    def get_profile(user: User) -> dict:
        if not user.profile:
            profile = UserProfile(user=user)
            db.session.add(profile)
            db.session.commit()
        return user.to_dict(include_profile=True)

    @staticmethod
    def update_profile(user: User, data: dict) -> dict:
        if not user.profile:
            user.profile = UserProfile(user=user)
            db.session.add(user.profile)

        updated_fields = []
        if "full_name" in data:
            user.full_name = data["full_name"].strip()
            updated_fields.append("full_name")

        profile_fields = (
            "phone",
            "alternate_phone",
            "address_line1",
            "address_line2",
            "city",
            "district",
            "state",
            "postal_code",
            "country",
            "bio",
            "preferred_language",
        )
        for field in profile_fields:
            if field in data:
                setattr(user.profile, field, data[field])
                updated_fields.append(field)

        if "notification_preferences" in data:
            user.profile.notification_preferences_json = data["notification_preferences"]
            updated_fields.append("notification_preferences")

        AuditService.log(
            action="profile.update",
            entity_type="user_profile",
            entity_id=user.profile.id or user.id,
            actor=user,
            details={"updated_fields": updated_fields},
        )
        db.session.commit()
        return user.to_dict(include_profile=True)

    @staticmethod
    def update_profile_image(user: User, file_storage) -> dict:
        if not user.profile:
            user.profile = UserProfile(user=user)
            db.session.add(user.profile)

        filename = save_profile_image(file_storage)
        user.profile.profile_image_path = filename

        AuditService.log(
            action="profile.image_update",
            entity_type="user_profile",
            entity_id=user.profile.id or user.id,
            actor=user,
            details={"filename": filename},
        )
        db.session.commit()
        return user.to_dict(include_profile=True)

    @staticmethod
    def get_activity_history(user: User, page: int, per_page: int) -> dict:
        query = AuditRepository.list_filtered_query(actor_user_id=user.id)
        return paginate_query(query, lambda item: item.to_dict(), page, per_page)
