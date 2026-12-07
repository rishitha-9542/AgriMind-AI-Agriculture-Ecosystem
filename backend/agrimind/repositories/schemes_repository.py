"""Repository layer for Government Schemes Catalog."""

from sqlalchemy import or_

from agrimind.extensions import db
from agrimind.models.schemes import GovernmentScheme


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
