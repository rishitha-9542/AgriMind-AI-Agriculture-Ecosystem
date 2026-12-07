"""Marshmallow schemas for Farmer Community Forum."""

from marshmallow import Schema, fields, validate

from agrimind.common.constants import COMMUNITY_CATEGORIES


class CommunityPostCreateSchema(Schema):
    category = fields.Str(load_default="general", validate=validate.OneOf(COMMUNITY_CATEGORIES))
    title = fields.Str(required=True, validate=validate.Length(min=4, max=180))
    body = fields.Str(required=True, validate=validate.Length(min=5, max=6000))
    crop_tag = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=60))
    region_tag = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=80))


class CommunityReplyCreateSchema(Schema):
    body = fields.Str(required=True, validate=validate.Length(min=2, max=4000))
