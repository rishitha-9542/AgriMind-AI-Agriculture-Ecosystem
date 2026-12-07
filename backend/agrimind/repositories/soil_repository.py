"""Repository layer for SoilTest and SoilLabReport records."""

from sqlalchemy import or_

from agrimind.extensions import db
from agrimind.models.farm import Farm
from agrimind.models.soil import SoilLabReport, SoilTest


def _apply_farm_scope(query, model_cls, user_id: int, permissions: set[str]):
    """Restrict a Farm-joined query to records visible under the user's RBAC permissions."""
    if "farms:read_all" in permissions or "plots:read_all" in permissions:
        return query
    clauses = []
    if "farms:read_own" in permissions or "plots:read_own" in permissions:
        clauses.append(Farm.owner_id == user_id)
    if "farms:read_assigned" in permissions or "plots:read_assigned" in permissions:
        clauses.append(Farm.assigned_officer_id == user_id)
    if clauses:
        return query.filter(or_(*clauses))
    return query.filter(model_cls.id == -1)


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
        query = _apply_farm_scope(
            SoilTest.query.join(Farm, SoilTest.farm_id == Farm.id),
            SoilTest,
            user_id,
            permissions,
        )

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


class LabReportRepository:
    @staticmethod
    def get_by_id(report_id: int) -> SoilLabReport | None:
        return db.session.get(SoilLabReport, report_id)

    @staticmethod
    def get_by_report_code(report_code: str) -> SoilLabReport | None:
        return SoilLabReport.query.filter_by(report_code=report_code).first()

    @staticmethod
    def list_accessible_query(
        user_id: int,
        permissions: set[str],
        farm_id: int | None = None,
        plot_id: int | None = None,
        soil_test_id: int | None = None,
        status: str | None = None,
        search: str | None = None,
    ):
        query = _apply_farm_scope(
            SoilLabReport.query.join(Farm, SoilLabReport.farm_id == Farm.id),
            SoilLabReport,
            user_id,
            permissions,
        )

        if farm_id is not None:
            query = query.filter(SoilLabReport.farm_id == farm_id)
        if plot_id is not None:
            query = query.filter(SoilLabReport.plot_id == plot_id)
        if soil_test_id is not None:
            query = query.filter(SoilLabReport.soil_test_id == soil_test_id)
        if status:
            query = query.filter(SoilLabReport.status == status.strip())
        if search:
            term = f"%{search.strip()}%"
            query = query.filter(
                or_(
                    SoilLabReport.report_code.ilike(term),
                    SoilLabReport.lab_name.ilike(term),
                    SoilLabReport.summary_findings.ilike(term),
                )
            )

        return query.order_by(SoilLabReport.report_date.desc(), SoilLabReport.id.desc())
