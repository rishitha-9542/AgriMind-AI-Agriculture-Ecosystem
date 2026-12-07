"""Business logic for Consultation Follow-Up Tasks and Farmer Community Reputation Analytics."""

from collections import Counter
from datetime import date, datetime, timezone

from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.advisory_extras import ConsultationFollowupTask
from agrimind.models.community import CommunityPost, CommunityReply
from agrimind.models.consultation import ExpertConsultation


def _utcnow_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class AdvisoryReputationService:
    """Manages post-consultation follow-up checklists and community contributor reputation."""

    @staticmethod
    def _ensure_consultation_participant(user, consultation: ExpertConsultation) -> None:
        if user.role == "admin":
            return
        if consultation.farmer_id == user.id or consultation.expert_id == user.id:
            return
        raise ApiError("Access denied for this consultation follow-up.", status_code=403, code="FORBIDDEN")

    @classmethod
    def list_followups(cls, user, consultation_id: int) -> list[dict]:
        consultation = db.session.get(ExpertConsultation, consultation_id)
        if not consultation:
            raise ApiError("Consultation not found.", status_code=404, code="CONSULTATION_NOT_FOUND")
        cls._ensure_consultation_participant(user, consultation)
        rows = (
            ConsultationFollowupTask.query.filter(ConsultationFollowupTask.consultation_id == consultation_id)
            .order_by(ConsultationFollowupTask.due_date.asc(), ConsultationFollowupTask.id.asc())
            .all()
        )
        return [r.to_dict() for r in rows]

    @classmethod
    def create_followup(cls, user, consultation_id: int, payload: dict) -> dict:
        consultation = db.session.get(ExpertConsultation, consultation_id)
        if not consultation:
            raise ApiError("Consultation not found.", status_code=404, code="CONSULTATION_NOT_FOUND")
        cls._ensure_consultation_participant(user, consultation)

        task_title = (payload.get("task_title") or "").strip()
        if len(task_title) < 3:
            raise ApiError("task_title must be at least 3 characters.", status_code=400, code="INVALID_TASK")
        raw_due = payload.get("due_date")
        try:
            due = date.fromisoformat(raw_due) if isinstance(raw_due, str) else raw_due
        except ValueError as exc:
            raise ApiError("Invalid ISO due_date.", status_code=400, code="INVALID_DATE") from exc
        if not due:
            due = date.today()

        task = ConsultationFollowupTask(
            consultation_id=consultation_id,
            created_by_id=user.id,
            task_title=task_title[:160],
            dosage_instruction=(payload.get("dosage_instruction") or "")[:255] or None,
            due_date=due,
            status="pending",
        )
        db.session.add(task)
        db.session.commit()
        return task.to_dict()

    @classmethod
    def complete_followup(cls, user, task_id: int) -> dict:
        task = db.session.get(ConsultationFollowupTask, task_id)
        if not task:
            raise ApiError("Follow-up task not found.", status_code=404, code="TASK_NOT_FOUND")
        cls._ensure_consultation_participant(user, task.consultation)
        task.status = "completed"
        task.completed_at = _utcnow_naive()
        db.session.commit()
        return task.to_dict()

    @staticmethod
    def get_community_contributors(limit: int = 10) -> list[dict]:
        board: dict[int, dict] = {}
        for post in CommunityPost.query.all():
            uid = post.author_id
            entry = board.setdefault(
                uid,
                {
                    "user_id": uid,
                    "full_name": post.author.full_name if post.author else f"User #{uid}",
                    "role": post.author.role if post.author else "farmer",
                    "posts_count": 0,
                    "replies_count": 0,
                    "verified_answers_count": 0,
                    "upvotes_received": 0,
                },
            )
            entry["posts_count"] += 1
            entry["upvotes_received"] += int(post.upvotes_count or 0)

        for reply in CommunityReply.query.all():
            uid = reply.author_id
            entry = board.setdefault(
                uid,
                {
                    "user_id": uid,
                    "full_name": reply.author.full_name if reply.author else f"User #{uid}",
                    "role": reply.author.role if reply.author else "farmer",
                    "posts_count": 0,
                    "replies_count": 0,
                    "verified_answers_count": 0,
                    "upvotes_received": 0,
                },
            )
            entry["replies_count"] += 1
            if reply.is_verified_answer:
                entry["verified_answers_count"] += 1

        ranked = []
        for entry in board.values():
            score = (
                entry["posts_count"] * 3
                + entry["replies_count"] * 5
                + entry["verified_answers_count"] * 15
                + entry["upvotes_received"] * 2
            )
            entry["reputation_score"] = score
            ranked.append(entry)

        ranked.sort(key=lambda r: (-r["reputation_score"], -r["verified_answers_count"], r["full_name"]))
        return ranked[:max(1, limit)]

    @staticmethod
    def get_community_stats() -> dict:
        posts = CommunityPost.query.all()
        replies = CommunityReply.query.all()
        tag_counts = Counter(p.crop_tag for p in posts if p.crop_tag)
        return {
            "total_posts": len(posts),
            "resolved_posts": sum(1 for p in posts if p.is_resolved),
            "total_replies": len(replies),
            "verified_answers": sum(1 for r in replies if r.is_verified_answer),
            "total_upvotes": sum(int(p.upvotes_count or 0) for p in posts),
            "top_crop_tags": [{"crop_tag": tag, "count": cnt} for tag, cnt in tag_counts.most_common(5)],
        }
