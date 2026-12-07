"""ORM model for Expert Consultation post-advisory follow-up action tasks."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class ConsultationFollowupTask(TimestampMixin, db.Model):
    """Actionable field follow-up task or spray schedule prescribed in an expert consultation."""

    __tablename__ = "consultation_followup_tasks"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    consultation_id = db.Column(
        BIGINT_PK, db.ForeignKey("expert_consultations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    task_title = db.Column(db.String(160), nullable=False)
    dosage_instruction = db.Column(db.String(255), nullable=True)
    due_date = db.Column(db.Date, nullable=False, index=True)
    status = db.Column(db.String(30), nullable=False, default="pending", index=True)
    completed_at = db.Column(db.DateTime, nullable=True)

    consultation = db.relationship("ExpertConsultation", foreign_keys=[consultation_id])
    created_by = db.relationship("User", foreign_keys=[created_by_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "consultation_id": self.consultation_id,
            "task_title": self.task_title,
            "dosage_instruction": self.dosage_instruction,
            "due_date": self.due_date.isoformat() if self.due_date else None,
            "status": self.status,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "created_by_name": self.created_by.full_name if self.created_by else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
