"""ORM models for Expert Consultation Bookings and Advisory Messaging."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin, utcnow


class ExpertConsultation(TimestampMixin, db.Model):
    """Advisory session request between a farmer and an agronomist."""

    __tablename__ = "expert_consultations"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farmer_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    expert_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="SET NULL"), nullable=True, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="SET NULL"), nullable=True, index=True)
    linked_disease_detection_id = db.Column(
        BIGINT_PK, db.ForeignKey("disease_detections.id", ondelete="SET NULL"), nullable=True
    )
    linked_soil_test_id = db.Column(BIGINT_PK, db.ForeignKey("soil_tests.id", ondelete="SET NULL"), nullable=True)

    consultation_code = db.Column(db.String(50), unique=True, nullable=False, index=True)
    topic = db.Column(db.String(40), nullable=False, default="crop_disease", index=True)
    mode = db.Column(db.String(30), nullable=False, default="chat")
    subject = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, nullable=False)

    preferred_date = db.Column(db.Date, nullable=False, index=True)
    preferred_time = db.Column(db.String(20), nullable=False, default="10:00")
    status = db.Column(db.String(30), nullable=False, default="requested", index=True)

    diagnosis_summary = db.Column(db.Text, nullable=True)
    prescription_notes = db.Column(db.Text, nullable=True)
    resolved_at = db.Column(db.DateTime, nullable=True)
    farmer_rating = db.Column(db.Integer, nullable=True)

    farmer = db.relationship("User", foreign_keys=[farmer_id])
    expert = db.relationship("User", foreign_keys=[expert_id])
    farm = db.relationship("Farm", foreign_keys=[farm_id])
    plot = db.relationship("FarmPlot", foreign_keys=[plot_id])
    messages = db.relationship(
        "ConsultationMessage",
        back_populates="consultation",
        cascade="all, delete-orphan",
        order_by="ConsultationMessage.sent_at.asc(), ConsultationMessage.id.asc()",
    )

    def to_dict(self, include_messages: bool = False) -> dict:
        payload = {
            "id": self.id,
            "farmer_id": self.farmer_id,
            "farmer_name": self.farmer.full_name if self.farmer else None,
            "expert_id": self.expert_id,
            "expert_name": self.expert.full_name if self.expert else None,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "plot_id": self.plot_id,
            "plot_name": self.plot.name if self.plot else None,
            "linked_disease_detection_id": self.linked_disease_detection_id,
            "linked_soil_test_id": self.linked_soil_test_id,
            "consultation_code": self.consultation_code,
            "topic": self.topic,
            "mode": self.mode,
            "subject": self.subject,
            "description": self.description,
            "preferred_date": self.preferred_date.isoformat() if self.preferred_date else None,
            "preferred_time": self.preferred_time,
            "status": self.status,
            "diagnosis_summary": self.diagnosis_summary,
            "prescription_notes": self.prescription_notes,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "farmer_rating": self.farmer_rating,
            "message_count": len(self.messages),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if include_messages:
            payload["messages"] = [m.to_dict() for m in self.messages]
        return payload


class ConsultationMessage(TimestampMixin, db.Model):
    """Advisory message posted inside a consultation thread."""

    __tablename__ = "consultation_messages"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    consultation_id = db.Column(
        BIGINT_PK, db.ForeignKey("expert_consultations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    sender_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    message_text = db.Column(db.Text, nullable=False)
    is_prescription = db.Column(db.Boolean, nullable=False, default=False)
    sent_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    consultation = db.relationship("ExpertConsultation", back_populates="messages")
    sender = db.relationship("User", foreign_keys=[sender_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "consultation_id": self.consultation_id,
            "sender_id": self.sender_id,
            "sender_name": self.sender.full_name if self.sender else None,
            "sender_role": self.sender.role if self.sender else None,
            "message_text": self.message_text,
            "is_prescription": self.is_prescription,
            "sent_at": self.sent_at.isoformat() if self.sent_at else None,
        }


DAY_NAMES = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


class ExpertAvailabilitySlot(TimestampMixin, db.Model):
    """Weekly recurring consultation availability window published by an agronomist."""

    __tablename__ = "expert_availability_slots"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    expert_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    day_of_week = db.Column(db.Integer, nullable=False, index=True)
    start_time = db.Column(db.String(10), nullable=False)
    end_time = db.Column(db.String(10), nullable=False)
    consultation_mode = db.Column(db.String(30), nullable=False, default="chat")
    max_sessions_per_day = db.Column(db.Integer, nullable=False, default=4)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    expert = db.relationship("User", foreign_keys=[expert_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "expert_id": self.expert_id,
            "expert_name": self.expert.full_name if self.expert else None,
            "day_of_week": self.day_of_week,
            "day_name": DAY_NAMES[self.day_of_week] if 0 <= self.day_of_week < 7 else str(self.day_of_week),
            "start_time": self.start_time,
            "end_time": self.end_time,
            "consultation_mode": self.consultation_mode,
            "max_sessions_per_day": self.max_sessions_per_day,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
