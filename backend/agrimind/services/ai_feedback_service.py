"""Phase 7A AI Recommendation & Disease Detection Outcome Feedback Service."""

from __future__ import annotations

from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.ai_monitoring import AiRecommendationFeedback
from agrimind.models.ai_records import CropRecommendation, DiseaseDetection
from agrimind.services.audit_service import AuditService

VALID_ADOPTION = {"adopted", "partially_adopted", "skipped", "inaccurate"}


class AiFeedbackService:
    """Captures outcome ratings and computes real-world AI accuracy & adoption metrics."""

    @staticmethod
    def _can_read_all(user) -> bool:
        perms = set(user.permissions)
        return "ai:models_manage" in perms or "farms:read_all" in perms

    @staticmethod
    def submit_feedback(user, payload: dict) -> dict:
        rec_id = payload.get("recommendation_id")
        det_id = payload.get("detection_id")
        if bool(rec_id) == bool(det_id):
            raise ApiError(
                "Provide exactly one of recommendation_id or detection_id.",
                status_code=400,
                code="INVALID_FEEDBACK_TARGET",
            )

        if rec_id is not None:
            target = db.session.get(CropRecommendation, rec_id)
            if target is None:
                raise ApiError("Crop recommendation not found.", status_code=404, code="RECOMMENDATION_NOT_FOUND")
            target_kind = "crop_recommendation"
        else:
            target = db.session.get(DiseaseDetection, det_id)
            if target is None:
                raise ApiError("Disease detection not found.", status_code=404, code="DETECTION_NOT_FOUND")
            target_kind = "disease_detection"

        if target.user_id != user.id and not AiFeedbackService._can_read_all(user):
            raise ApiError("Cannot submit feedback on another user's prediction.", status_code=403, code="FORBIDDEN")

        rating = payload.get("rating_1_to_5")
        if not isinstance(rating, int) or rating < 1 or rating > 5:
            raise ApiError("rating_1_to_5 must be an integer between 1 and 5.", status_code=400, code="INVALID_RATING")

        adoption = str(payload.get("adoption_status") or "adopted").strip().lower()
        if adoption not in VALID_ADOPTION:
            raise ApiError(
                f"adoption_status must be one of {sorted(VALID_ADOPTION)}.",
                status_code=400,
                code="INVALID_ADOPTION_STATUS",
            )

        actual_yield = payload.get("actual_yield_kg_acre")
        if actual_yield is not None:
            actual_yield = float(actual_yield)
            if actual_yield < 0:
                raise ApiError("actual_yield_kg_acre cannot be negative.", status_code=400, code="INVALID_YIELD")

        record = AiRecommendationFeedback(
            user_id=user.id,
            recommendation_id=rec_id,
            detection_id=det_id,
            feedback_target=target_kind,
            rating_1_to_5=rating,
            adoption_status=adoption,
            actual_crop_grown=(str(payload["actual_crop_grown"]).strip()[:80] if payload.get("actual_crop_grown") else None),
            actual_yield_kg_acre=actual_yield,
            outcome_notes=(str(payload["outcome_notes"]).strip()[:400] if payload.get("outcome_notes") else None),
        )
        db.session.add(record)
        db.session.flush()
        AuditService.log(
            action="ai.feedback.submitted",
            entity_type="ai_recommendation_feedback",
            entity_id=record.id,
            actor=user,
            details={"feedback_target": target_kind, "rating_1_to_5": rating, "adoption_status": adoption},
        )
        db.session.commit()
        return record.to_dict()

    @staticmethod
    def list_feedback(user, recommendation_id: int | None = None, detection_id: int | None = None) -> list[dict]:
        query = AiRecommendationFeedback.query
        if not AiFeedbackService._can_read_all(user):
            query = query.filter(AiRecommendationFeedback.user_id == user.id)
        if recommendation_id is not None:
            query = query.filter(AiRecommendationFeedback.recommendation_id == recommendation_id)
        if detection_id is not None:
            query = query.filter(AiRecommendationFeedback.detection_id == detection_id)
        rows = query.order_by(AiRecommendationFeedback.created_at.desc(), AiRecommendationFeedback.id.desc()).limit(50).all()
        return [r.to_dict() for r in rows]

    @staticmethod
    def accuracy_summary(user) -> dict:
        query = AiRecommendationFeedback.query
        if not AiFeedbackService._can_read_all(user):
            query = query.filter(AiRecommendationFeedback.user_id == user.id)
        rows = query.all()
        total = len(rows)
        if total == 0:
            return {
                "total_feedback": 0,
                "avg_rating": 0.0,
                "adoption_rate_pct": 0.0,
                "crop_feedback_count": 0,
                "disease_feedback_count": 0,
                "crop_match_rate_pct": None,
                "avg_realized_yield_kg_acre": None,
            }

        adopted = sum(1 for r in rows if r.adoption_status in {"adopted", "partially_adopted"})
        avg_rating = round(sum(r.rating_1_to_5 for r in rows) / total, 2)

        crop_rows = [r for r in rows if r.feedback_target == "crop_recommendation"]
        disease_rows = [r for r in rows if r.feedback_target == "disease_detection"]

        comparable = [
            r for r in crop_rows if r.actual_crop_grown and r.recommendation and r.recommendation.recommended_crop
        ]
        crop_match_pct = (
            round(
                sum(
                    1
                    for r in comparable
                    if r.actual_crop_grown.strip().lower() == r.recommendation.recommended_crop.strip().lower()
                )
                / len(comparable)
                * 100.0,
                1,
            )
            if comparable
            else None
        )

        yields = [float(r.actual_yield_kg_acre) for r in rows if r.actual_yield_kg_acre is not None]
        avg_yield = round(sum(yields) / len(yields), 1) if yields else None

        return {
            "total_feedback": total,
            "avg_rating": avg_rating,
            "adoption_rate_pct": round(adopted / total * 100.0, 1),
            "crop_feedback_count": len(crop_rows),
            "disease_feedback_count": len(disease_rows),
            "crop_match_rate_pct": crop_match_pct,
            "avg_realized_yield_kg_acre": avg_yield,
        }
