"""Marshmallow schemas for authentication, user management, and RBAC."""

from marshmallow import Schema, ValidationError, fields, validate, validates

from agrimind.common.constants import ALL_ROLES, SELF_REGISTER_ROLES


def validate_password_strength(value: str) -> None:
    """Enforce strong password rules (min 8 chars, upper, lower, digit)."""
    if len(value) < 8:
        raise ValidationError("Password must be at least 8 characters long.")
    if not any(ch.isupper() for ch in value):
        raise ValidationError("Password must include at least one uppercase letter.")
    if not any(ch.islower() for ch in value):
        raise ValidationError("Password must include at least one lowercase letter.")
    if not any(ch.isdigit() for ch in value):
        raise ValidationError("Password must include at least one number.")


class RegisterSchema(Schema):
    full_name = fields.Str(required=True, validate=validate.Length(min=2, max=120))
    email = fields.Email(required=True, validate=validate.Length(max=255))
    password = fields.Str(required=True, load_only=True)
    role = fields.Str(load_default="farmer", validate=validate.OneOf(SELF_REGISTER_ROLES))
    phone = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=30))
    district = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=100))
    state = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=100))

    @validates("password")
    def check_password(self, value: str, **kwargs) -> None:
        validate_password_strength(value)


class LoginSchema(Schema):
    email = fields.Email(required=True)
    password = fields.Str(required=True, load_only=True, validate=validate.Length(min=1, max=128))


class ForgotPasswordSchema(Schema):
    email = fields.Email(required=True)


class ResetPasswordSchema(Schema):
    token = fields.Str(required=True, validate=validate.Length(min=10, max=255))
    new_password = fields.Str(required=True, load_only=True)

    @validates("new_password")
    def check_password(self, value: str, **kwargs) -> None:
        validate_password_strength(value)


class ChangePasswordSchema(Schema):
    current_password = fields.Str(required=True, load_only=True)
    new_password = fields.Str(required=True, load_only=True)

    @validates("new_password")
    def check_password(self, value: str, **kwargs) -> None:
        validate_password_strength(value)


class ProfileUpdateSchema(Schema):
    full_name = fields.Str(validate=validate.Length(min=2, max=120))
    phone = fields.Str(allow_none=True, validate=validate.Length(max=30))
    alternate_phone = fields.Str(allow_none=True, validate=validate.Length(max=30))
    address_line1 = fields.Str(allow_none=True, validate=validate.Length(max=255))
    address_line2 = fields.Str(allow_none=True, validate=validate.Length(max=255))
    city = fields.Str(allow_none=True, validate=validate.Length(max=100))
    district = fields.Str(allow_none=True, validate=validate.Length(max=100))
    state = fields.Str(allow_none=True, validate=validate.Length(max=100))
    postal_code = fields.Str(allow_none=True, validate=validate.Length(max=20))
    country = fields.Str(validate=validate.Length(min=2, max=100))
    bio = fields.Str(allow_none=True, validate=validate.Length(max=1000))
    preferred_language = fields.Str(validate=validate.OneOf(["en"]))
    notification_preferences = fields.Dict(keys=fields.Str(), values=fields.Bool())


class AdminCreateUserSchema(Schema):
    full_name = fields.Str(required=True, validate=validate.Length(min=2, max=120))
    email = fields.Email(required=True, validate=validate.Length(max=255))
    password = fields.Str(required=True, load_only=True)
    role = fields.Str(required=True, validate=validate.OneOf(ALL_ROLES))
    is_active = fields.Bool(load_default=True)
    phone = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=30))

    @validates("password")
    def check_password(self, value: str, **kwargs) -> None:
        validate_password_strength(value)


class UserStatusUpdateSchema(Schema):
    is_active = fields.Bool(required=True)
    reason = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=255))


class UserRoleUpdateSchema(Schema):
    role = fields.Str(required=True, validate=validate.OneOf(ALL_ROLES))


class RolePermissionsUpdateSchema(Schema):
    permissions = fields.List(fields.Str(validate=validate.Length(min=2, max=80)), required=True)
