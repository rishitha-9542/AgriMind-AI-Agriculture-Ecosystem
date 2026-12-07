"""Repository layer for SoilTest records."""

from sqlalchemy import or_

from agrimind.extensions import db
from agrimind.models.farm import Farm
from agrimind.models.soil import SoilTest


class SoilTestRepository:
    @staticmethod
    def get_by_id(test_id: int) -> SoilTest | None:
        return db.session.get(SoilTest, test_id)

    @staticmethod
    def get_by_sample_code(sample_code: str) -> SoilTest | None:
        return SoilTest.query.filter_by(sample_code=sample_code).first()

    @staticmethod
    def list_accessible_query(
        user_id: int,
        permissions: set[str],
        farm_id: int | None = None,
        plot_id: int | None = None,
        health_rating: str | None = None,
        testing_method: str | None = None,
        search: str | None = None,
    ):
        query = SoilTest.query.join(Farm, SoilTest.farm_id == Farm.id)
        if "farms:read_all" in permissions or "plots:read_all" in permissions:
            pass
        else:
            clauses = []
            if "farms:read_own" in permissions or "plots:read_own" in permissions:
                clauses.append(Farm.owner_id == user_id)
            if "farms:read_assigned" in permissions or "plots:read_assigned" in permissions:
                clauses.append(Farm.assigned_officer_id == user_id)
            if clauses:
                query = query.filter(or_(*clauses))
            else:
                query = query.filter(SoilTest.id == -1)

        if farm_id is not None:
            query = query.filter(SoilTest.farm_id == farm_id)
        if plot_id is not None:
            query = query.filter(SoilTest.plot_id == plot_id)
        if health_rating:
            query = query.filter(SoilTest.health_rating == health_rating.strip())
        if testing_method:
            query = query.filter(SoilTest.testing_method == testing_method.strip())
        if search:
            term = f"%{search.strip()}%"
            query = query.filter(or_(SoilTest.sample_code.ilike(term), SoilTest.notes.ilike(term)))

        return query.order_by(SoilTest.sample_date.desc(), SoilTest.id.desc())
