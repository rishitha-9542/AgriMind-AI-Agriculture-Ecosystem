"""Repository layer for Expert Consultations."""

from sqlalchemy import or_

from agrimind.extensions import db
from agrimind.models.consultation import ExpertConsultation
from agrimind.models.user import Role, User


class ConsultationRepository:
    @staticmethod
    def get_by_id(consultation_id: int) -> ExpertConsultation | None:
        return db.session.get(ExpertConsultation, consultation_id)

    @staticmethod
    def list_experts():
        return (
            User.query.join(Role, User.role_id == Role.id)
            .filter(Role.name == "agronomist", User.is_active.is_(True))
            .order_by(User.full_name.asc())
            .all()
        )

    @staticmethod
    def list_accessible_query(
        user_id: int,
        is_admin: bool = False,
        status: str | None = None,
        topic: str | None = None,
    ):
        query = ExpertConsultation.query
        if not is_admin:
            query = query.filter(
                or_(ExpertConsultation.farmer_id == user_id, ExpertConsultation.expert_id == user_id)
            )
        if status:
            query = query.filter(ExpertConsultation.status == status.strip())
        if topic:
            query = query.filter(ExpertConsultation.topic == topic.strip())
        return query.order_by(ExpertConsultation.preferred_date.desc(), ExpertConsultation.id.desc())
