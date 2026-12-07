"""Marshmallow schemas for Expert Consultation Booking and Advisory Messages."""

from marshmallow import Schema, fields, validate

from agrimind.common.constants import CONSULTATION_MODES, CONSULTATION_TOPICS


class ConsultationCreateSchema(Schema):
    expert_id = fields.Int(required=True)
    farm_id = fields.Int(load_default=None, allow_none=True)
    plot_id = fields.Int(load_default=None, allow_none=True)
    linked_disease_detection_id = fields.Int(load_default=None, allow_none=True)
    linked_soil_test_id = fields.Int(load_default=None, allow_none=True)
    topic = fields.Str(load_default="crop_disease", validate=validate.OneOf(CONSULTATION_TOPICS))
    mode = fields.Str(load_default="chat", validate=validate.OneOf(CONSULTATION_MODES))
    subject = fields.Str(required=True, validate=validate.Length(min=3, max=160))
    description = fields.Str(required=True, validate=validate.Length(min=5, max=4000))
    preferred_date = fields.Date(required=True)
    preferred_time = fields.Str(load_default="10:00", validate=validate.Regexp(r"^\d{2}:\d{2}$"))


class ConsultationMessageSchema(Schema):
    message_text = fields.Str(required=True, validate=validate.Length(min=1, max=4000))
    is_prescription = fields.Bool(load_default=False)


class ConsultationResolveSchema(Schema):
    diagnosis_summary = fields.Str(required=True, validate=validate.Length(min=3, max=3000))
    prescription_notes = fields.Str(required=True, validate=validate.Length(min=3, max=4000))


class ConsultationRateSchema(Schema):
    rating = fields.Int(required=True, validate=validate.Range(min=1, max=5))


class ExpertAvailabilitySlotCreateSchema(Schema):
    day_of_week = fields.Int(required=True, validate=validate.Range(min=0, max=6))
    start_time = fields.Str(required=True, validate=validate.Regexp(r"^\d{2}:\d{2}$"))
    end_time = fields.Str(required=True, validate=validate.Regexp(r"^\d{2}:\d{2}$"))
    consultation_mode = fields.Str(load_default="chat", validate=validate.OneOf(CONSULTATION_MODES))
    max_sessions_per_day = fields.Int(load_default=4, validate=validate.Range(min=1, max=30))
