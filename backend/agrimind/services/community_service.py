"""Business logic service for Farmer Community Discussions, Verified Answers, and Upvotes."""

from sqlalchemy import or_

from agrimind.common.errors import ApiError
from agrimind.common.pagination import paginate_query
from agrimind.extensions import db
from agrimind.models.community import CommunityPost, CommunityReaction, CommunityReply
from agrimind.models.user import User
from agrimind.services.audit_service import AuditService


class CommunityService:
    """Manages farmer community Q&A discussions, upvotes, and accepted solutions."""

    @classmethod
    def list_posts(
        cls,
        page: int,
        per_page: int,
        category: str | None = None,
        crop_tag: str | None = None,
        resolved_only: bool = False,
        search: str | None = None,
    ) -> dict:
        query = CommunityPost.query
        if category:
            query = query.filter(CommunityPost.category == category.strip())
        if crop_tag:
            query = query.filter(CommunityPost.crop_tag.ilike(f"%{crop_tag.strip()}%"))
        if resolved_only:
            query = query.filter(CommunityPost.is_resolved.is_(True))
        if search:
            term = f"%{search.strip()}%"
            query = query.filter(or_(CommunityPost.title.ilike(term), CommunityPost.body.ilike(term)))
        query = query.order_by(CommunityPost.is_pinned.desc(), CommunityPost.created_at.desc(), CommunityPost.id.desc())
        return paginate_query(query, lambda p: p.to_dict(include_replies=False), page, per_page)

    @classmethod
    def create_post(cls, user: User, data: dict) -> dict:
        post = CommunityPost(
            author_id=user.id,
            category=data.get("category", "general"),
            title=data["title"].strip(),
            body=data["body"].strip(),
            crop_tag=data.get("crop_tag"),
            region_tag=data.get("region_tag"),
        )
        db.session.add(post)
        db.session.flush()
        AuditService.log(
            action="community_post.create",
            entity_type="community_post",
            entity_id=post.id,
            actor=user,
            details={"category": post.category, "title": post.title},
        )
        db.session.commit()
        return post.to_dict(include_replies=True)

    @classmethod
    def get_post(cls, post_id: int) -> dict:
        post = db.session.get(CommunityPost, post_id)
        if not post:
            raise ApiError("Community discussion post not found.", status_code=404, code="POST_NOT_FOUND")
        return post.to_dict(include_replies=True)

    @classmethod
    def add_reply(cls, user: User, post_id: int, body: str) -> dict:
        post = db.session.get(CommunityPost, post_id)
        if not post:
            raise ApiError("Community discussion post not found.", status_code=404, code="POST_NOT_FOUND")

        reply = CommunityReply(
            post_id=post.id,
            author_id=user.id,
            body=body.strip(),
            is_verified_answer=(user.role == "agronomist"),
        )
        db.session.add(reply)
        post.replies_count = (post.replies_count or 0) + 1
        db.session.commit()
        return reply.to_dict()

    @classmethod
    def toggle_upvote(cls, user: User, post_id: int) -> dict:
        post = db.session.get(CommunityPost, post_id)
        if not post:
            raise ApiError("Community discussion post not found.", status_code=404, code="POST_NOT_FOUND")

        existing = CommunityReaction.query.filter_by(post_id=post.id, user_id=user.id).first()
        if existing:
            db.session.delete(existing)
            post.upvotes_count = max(0, (post.upvotes_count or 0) - 1)
            upvoted = False
        else:
            db.session.add(CommunityReaction(post_id=post.id, user_id=user.id))
            post.upvotes_count = (post.upvotes_count or 0) + 1
            upvoted = True
        db.session.commit()
        return {"post_id": post.id, "upvoted": upvoted, "upvotes_count": post.upvotes_count}

    @classmethod
    def accept_reply(cls, user: User, post_id: int, reply_id: int) -> dict:
        post = db.session.get(CommunityPost, post_id)
        if not post:
            raise ApiError("Community discussion post not found.", status_code=404, code="POST_NOT_FOUND")
        if user.id != post.author_id and "community:moderate" not in set(user.permissions):
            raise ApiError("Only the post author or moderator can accept an answer.", status_code=403, code="FORBIDDEN_ACCEPT_ANSWER")

        reply = db.session.get(CommunityReply, reply_id)
        if not reply or reply.post_id != post.id:
            raise ApiError("Reply not found for this post.", status_code=404, code="REPLY_NOT_FOUND")

        reply.is_verified_answer = True
        post.is_resolved = True
        db.session.commit()
        return post.to_dict(include_replies=True)

    @classmethod
    def delete_post(cls, user: User, post_id: int) -> None:
        post = db.session.get(CommunityPost, post_id)
        if not post:
            raise ApiError("Community discussion post not found.", status_code=404, code="POST_NOT_FOUND")
        if user.id != post.author_id and "community:moderate" not in set(user.permissions):
            raise ApiError("Only the post author or moderator can delete posts.", status_code=403, code="FORBIDDEN_POST_DELETE")
        db.session.delete(post)
        AuditService.log(
            action="community_post.delete",
            entity_type="community_post",
            entity_id=post_id,
            actor=user,
            details={"title": post.title},
        )
        db.session.commit()
