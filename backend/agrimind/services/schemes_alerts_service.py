"""Service logic for Government Scheme Bookmarks, Deadline Alerts, and Multi-Scheme Eligibility Matrix."""

from datetime import date, timedelta

from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.schemes import GovernmentScheme, SchemeApplication
from agrimind.models.schemes_extras import SchemeBookmark, SchemeDocumentCheck
from agrimind.services.schemes_service import SchemeEligibilityService


class SchemeAlertsService:
    """Provides scheme bookmarks, deadline alerts, multi-scheme eligibility rankings, and doc checklists."""

    @staticmethod
    def toggle_bookmark(user, scheme_id: int, reminder_notes: str | None = None) -> dict:
        scheme = db.session.get(GovernmentScheme, scheme_id)
        if not scheme:
            raise ApiError("Government scheme not found.", status_code=404, code="SCHEME_NOT_FOUND")
        existing = SchemeBookmark.query.filter_by(user_id=user.id, scheme_id=scheme_id).first()
        if existing:
            db.session.delete(existing)
            db.session.commit()
            return {"bookmarked": False, "scheme_id": scheme_id}

        bm = SchemeBookmark(user_id=user.id, scheme_id=scheme_id, reminder_notes=reminder_notes)
        db.session.add(bm)
        db.session.commit()
        return {"bookmarked": True, "scheme_id": scheme_id, "bookmark": bm.to_dict()}

    @staticmethod
    def list_bookmarks(user) -> list[dict]:
        rows = (
            SchemeBookmark.query.filter(SchemeBookmark.user_id == user.id)
            .order_by(SchemeBookmark.created_at.desc())
            .all()
        )
        return [r.to_dict() for r in rows]

    @staticmethod
    def get_upcoming_deadlines(within_days: int = 60) -> list[dict]:
        today = date.today()
        cutoff = today + timedelta(days=max(1, within_days))
        schemes = (
            GovernmentScheme.query.filter(
                GovernmentScheme.is_active.is_(True),
                GovernmentScheme.application_deadline.isnot(None),
                GovernmentScheme.application_deadline >= today,
                GovernmentScheme.application_deadline <= cutoff,
            )
            .order_by(GovernmentScheme.application_deadline.asc())
            .all()
        )
        return [
            {
                "scheme_id": s.id,
                "scheme_code": s.scheme_code,
                "title": s.title,
                "category": s.category,
                "application_deadline": s.application_deadline.isoformat(),
                "days_remaining": (s.application_deadline - today).days,
                "max_benefit_amount": float(s.max_benefit_amount) if s.max_benefit_amount is not None else None,
            }
            for s in schemes
        ]

    @staticmethod
    def get_eligibility_matrix(user, farm_id: int) -> list[dict]:
        schemes = GovernmentScheme.query.filter(GovernmentScheme.is_active.is_(True)).all()
        results = []
        for s in schemes:
            eval_res = SchemeEligibilityService.check_eligibility(user, s.id, farm_id)
            results.append(
                {
                    "scheme_id": s.id,
                    "scheme_code": s.scheme_code,
                    "title": s.title,
                    "category": s.category,
                    "max_benefit_amount": float(s.max_benefit_amount) if s.max_benefit_amount is not None else None,
                    "eligible": eval_res["eligible"],
                    "eligibility_score": eval_res["eligibility_score"],
                    "unmatched_reasons": eval_res["unmatched_reasons"],
                }
            )
        results.sort(key=lambda item: (-int(item["eligible"]), -item["eligibility_score"], item["title"]))
        return results

    @staticmethod
    def verify_application_documents(user, app_id: int, documents: list[dict]) -> list[dict]:
        application = db.session.get(SchemeApplication, app_id)
        if not application:
            raise ApiError("Scheme application not found.", status_code=404, code="APPLICATION_NOT_FOUND")
        created = []
        for doc in documents:
            name = (doc.get("document_name") or "").strip()
            if not name:
                continue
            row = SchemeDocumentCheck(
                application_id=application.id,
                verified_by_id=user.id,
                document_name=name[:120],
                is_verified=bool(doc.get("is_verified", True)),
                notes=doc.get("notes"),
            )
            db.session.add(row)
            created.append(row)
        db.session.commit()
        return [r.to_dict() for r in created]
