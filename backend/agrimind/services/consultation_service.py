"""Business logic service for Expert Consultations and Threaded Advisory."""

import uuid

from agrimind.common.errors import ApiError
from agrimind.common.pagination import paginate_query
from agrimind.extensions import db
from agrimind.models.base import utcnow
from agrimind.models.consultation import (
    ConsultationMessage,
    ExpertAvailabilitySlot,
    ExpertConsultation,
)
from agrimind.models.user import User
from agrimind.repositories.consultation_repository import ConsultationRepository
from agrimind.repositories.farm_repository import FarmRepository, PlotRepository
from agrimind.repositories.user_repository import UserRepository
from agrimind.services.audit_service import AuditService


class ConsultationService:
    """Manages farmer-expert consultations, threaded advisory messages, and prescriptions."""

    @classmethod
    def list_experts(cls) -> list[dict]:
        experts = ConsultationRepository.list_experts()
        return [
            {
                "id": u.id,
                "full_name": u.full_name,
                "email": u.email,
                "district": u.profile.district if u.profile else None,
                "state": u.profile.state if u.profile else None,
            }
            for u in experts
        ]

    @classmethod
    def list_consultations(
        cls, user: User, page: int, per_page: int, status: str | None = None, topic: str | None = None
    ) -> dict:
        is_admin = "farms:manage_all" in set(user.permissions) or user.role == "admin"
        query = ConsultationRepository.list_accessible_query(
            user_id=user.id, is_admin=is_admin, status=status, topic=topic
        )
        return paginate_query(query, lambda c: c.to_dict(include_messages=False), page, per_page)

    @classmethod
    def create_consultation(cls, user: User, data: dict) -> dict:
        expert = UserRepository.get_by_id(data["expert_id"])
        if not expert or not expert.is_active or expert.role not in ("agronomist", "admin"):
            raise ApiError("Selected expert is invalid or inactive.", status_code=400, code="INVALID_EXPERT")

        farm_id = data.get("farm_id")
        if farm_id is not None:
            farm = FarmRepository.get_by_id(farm_id)
            if not farm:
                raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
            if "farms:manage_all" not in set(user.permissions) and farm.owner_id != user.id:
                raise ApiError("Farm is not owned by you.", status_code=403, code="FORBIDDEN_FARM_ACCESS")

        plot_id = data.get("plot_id")
        if plot_id is not None:
            plot = PlotRepository.get_by_id(plot_id)
            if not plot:
                raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
            if farm_id is not None and plot.farm_id != farm_id:
                raise ApiError("Plot belongs to a different farm.", status_code=400, code="PLOT_FARM_MISMATCH")

        c = ExpertConsultation(
            farmer_id=user.id,
            expert_id=expert.id,
            farm_id=farm_id,
            plot_id=plot_id,
            linked_disease_detection_id=data.get("linked_disease_detection_id"),
            linked_soil_test_id=data.get("linked_soil_test_id"),
            consultation_code=f"CNS-{uuid.uuid4().hex[:6].upper()}",
            topic=data.get("topic", "crop_disease"),
            mode=data.get("mode", "chat"),
            subject=data["subject"].strip(),
            description=data["description"].strip(),
            preferred_date=data["preferred_date"],
            preferred_time=data.get("preferred_time", "10:00"),
            status="requested",
        )
        db.session.add(c)
        db.session.flush()
        AuditService.log(
            action="consultation.create",
            entity_type="expert_consultation",
            entity_id=c.id,
            actor=user,
            details={"consultation_code": c.consultation_code, "expert_id": expert.id, "topic": c.topic},
        )
        db.session.commit()
        return c.to_dict(include_messages=True)

    @staticmethod
    def _get_authorized(user: User, consultation_id: int) -> ExpertConsultation:
        c = ConsultationRepository.get_by_id(consultation_id)
        if not c:
            raise ApiError("Consultation not found.", status_code=404, code="CONSULTATION_NOT_FOUND")
        is_admin = "farms:manage_all" in set(user.permissions) or user.role == "admin"
        if not is_admin and user.id not in (c.farmer_id, c.expert_id):
            raise ApiError("You do not have access to this consultation.", status_code=403, code="FORBIDDEN_CONSULTATION_ACCESS")
        return c

    @classmethod
    def get_consultation(cls, user: User, consultation_id: int) -> dict:
        return cls._get_authorized(user, consultation_id).to_dict(include_messages=True)

    @classmethod
    def post_message(cls, user: User, consultation_id: int, data: dict) -> dict:
        c = cls._get_authorized(user, consultation_id)
        if c.status == "cancelled":
            raise ApiError("Cannot post messages to a cancelled consultation.", status_code=400, code="CONSULTATION_CANCELLED")

        msg = ConsultationMessage(
            consultation_id=c.id,
            sender_id=user.id,
            message_text=data["message_text"].strip(),
            is_prescription=bool(data.get("is_prescription", False)) and user.id == c.expert_id,
            sent_at=utcnow(),
        )
        db.session.add(msg)
        if c.status in ("requested", "scheduled") and user.id == c.expert_id:
            c.status = "in_progress"
        db.session.commit()
        return msg.to_dict()

    @classmethod
    def schedule_consultation(cls, user: User, consultation_id: int) -> dict:
        c = cls._get_authorized(user, consultation_id)
        is_admin = "farms:manage_all" in set(user.permissions) or user.role == "admin"
        if not is_admin and user.id != c.expert_id:
            raise ApiError("Only the assigned expert or admin can confirm this schedule.", status_code=403, code="FORBIDDEN_EXPERT_ACTION")
        c.status = "scheduled"
        db.session.commit()
        return c.to_dict(include_messages=True)

    @classmethod
    def resolve_consultation(cls, user: User, consultation_id: int, data: dict) -> dict:
        c = cls._get_authorized(user, consultation_id)
        is_admin = "farms:manage_all" in set(user.permissions) or user.role == "admin"
        if not is_admin and user.id != c.expert_id:
            raise ApiError("Only the assigned expert or admin can resolve this consultation.", status_code=403, code="FORBIDDEN_EXPERT_ACTION")

        c.diagnosis_summary = data["diagnosis_summary"].strip()
        c.prescription_notes = data["prescription_notes"].strip()
        c.status = "resolved"
        c.resolved_at = utcnow()
        AuditService.log(
            action="consultation.resolve",
            entity_type="expert_consultation",
            entity_id=c.id,
            actor=user,
            details={"consultation_code": c.consultation_code},
        )
        db.session.commit()
        return c.to_dict(include_messages=True)

    @classmethod
    def rate_consultation(cls, user: User, consultation_id: int, rating: int) -> dict:
        c = cls._get_authorized(user, consultation_id)
        if user.id != c.farmer_id:
            raise ApiError("Only the requesting farmer can rate this consultation.", status_code=403, code="FORBIDDEN_RATING")
        c.farmer_rating = rating
        db.session.commit()
        return c.to_dict(include_messages=False)

    @classmethod
    def list_expert_slots(cls, expert_id: int) -> list[dict]:
        slots = (
            ExpertAvailabilitySlot.query.filter_by(expert_id=expert_id, is_active=True)
            .order_by(ExpertAvailabilitySlot.day_of_week.asc(), ExpertAvailabilitySlot.start_time.asc())
            .all()
        )
        return [s.to_dict() for s in slots]

    @classmethod
    def create_availability_slot(cls, user: User, data: dict) -> dict:
        if data["end_time"] <= data["start_time"]:
            raise ApiError("end_time must be after start_time.", status_code=422, code="VALIDATION_ERROR")
        slot = ExpertAvailabilitySlot(
            expert_id=user.id,
            day_of_week=data["day_of_week"],
            start_time=data["start_time"],
            end_time=data["end_time"],
            consultation_mode=data.get("consultation_mode", "chat"),
            max_sessions_per_day=data.get("max_sessions_per_day", 4),
            is_active=True,
        )
        db.session.add(slot)
        db.session.commit()
        return slot.to_dict()

    @classmethod
    def delete_availability_slot(cls, user: User, slot_id: int) -> None:
        slot = db.session.get(ExpertAvailabilitySlot, slot_id)
        if not slot:
            raise ApiError("Availability slot not found.", status_code=404, code="SLOT_NOT_FOUND")
        if slot.expert_id != user.id and user.role != "admin":
            raise ApiError("You can only delete your own availability slots.", status_code=403, code="FORBIDDEN_SLOT_DELETE")
        db.session.delete(slot)
        db.session.commit()

    @classmethod
    def get_analytics(cls, user: User) -> dict:
        is_admin = "farms:manage_all" in set(user.permissions) or user.role == "admin"
        rows = ConsultationRepository.list_accessible_query(user_id=user.id, is_admin=is_admin).all()
        ratings = [r.farmer_rating for r in rows if r.farmer_rating is not None]
        topic_counts: dict[str, int] = {}
        for r in rows:
            topic_counts[r.topic] = topic_counts.get(r.topic, 0) + 1
        return {
            "total_consultations": len(rows),
            "resolved_count": sum(1 for r in rows if r.status == "resolved"),
            "open_count": sum(1 for r in rows if r.status in ("requested", "scheduled", "in_progress")),
            "avg_farmer_rating": round(sum(ratings) / len(ratings), 2) if ratings else None,
            "topic_distribution": topic_counts,
        }
