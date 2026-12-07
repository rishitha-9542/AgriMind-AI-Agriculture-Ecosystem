"""Repository layer for Government Schemes Catalog."""

from sqlalchemy import or_

from agrimind.extensions import db
from agrimind.models.schemes import GovernmentScheme, SchemeApplication


class SchemeRepository:
    @staticmethod
    def get_by_id(scheme_id: int) -> GovernmentScheme | None:
        return db.session.get(GovernmentScheme, scheme_id)

    @staticmethod
    def get_by_code(scheme_code: str) -> GovernmentScheme | None:
        return GovernmentScheme.query.filter_by(scheme_code=scheme_code).first()

    @staticmethod
    def list_catalog_query(
        category: str | None = None,
        state_scope: str | None = None,
        active_only: bool = True,
        search: str | None = None,
    ):
        query = GovernmentScheme.query
        if active_only:
            query = query.filter(GovernmentScheme.is_active.is_(True))
        if category:
            query = query.filter(GovernmentScheme.category == category.strip())
        if state_scope:
            query = query.filter(
                or_(
                    GovernmentScheme.state_scope.ilike(f"%{state_scope.strip()}%"),
                    GovernmentScheme.state_scope == "All India",
                )
            )
        if search:
            term = f"%{search.strip()}%"
            query = query.filter(
                or_(
                    GovernmentScheme.scheme_code.ilike(term),
                    GovernmentScheme.title.ilike(term),
                    GovernmentScheme.description.ilike(term),
                )
            )
        return query.order_by(GovernmentScheme.title.asc(), GovernmentScheme.id.desc())


class SchemeApplicationRepository:
    @staticmethod
    def get_by_id(app_id: int) -> SchemeApplication | None:
        return db.session.get(SchemeApplication, app_id)

    @staticmethod
    def find_active_application(scheme_id: int, farm_id: int) -> SchemeApplication | None:
        return SchemeApplication.query.filter(
            SchemeApplication.scheme_id == scheme_id,
            SchemeApplication.farm_id == farm_id,
            SchemeApplication.status.in_(("submitted", "under_review", "approved", "disbursed")),
        ).first()

    @staticmethod
    def list_accessible_query(user_id: int, is_reviewer: bool = False, status: str | None = None, farm_id: int | None = None):
        query = SchemeApplication.query
        if not is_reviewer:
            query = query.filter(SchemeApplication.applicant_id == user_id)
        if status:
            query = query.filter(SchemeApplication.status == status.strip())
        if farm_id is not None:
            query = query.filter(SchemeApplication.farm_id == farm_id)
        return query.order_by(SchemeApplication.applied_date.desc(), SchemeApplication.id.desc())
