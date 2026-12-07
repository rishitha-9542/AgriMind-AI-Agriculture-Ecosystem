"""ORM models for Farmer Community Discussions, Replies, and Upvote Reactions."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class CommunityPost(TimestampMixin, db.Model):
    """Community discussion topic started by a farmer, agronomist, or field officer."""

    __tablename__ = "community_posts"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    author_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    category = db.Column(db.String(40), nullable=False, default="general", index=True)
    title = db.Column(db.String(180), nullable=False)
    body = db.Column(db.Text, nullable=False)
    crop_tag = db.Column(db.String(60), nullable=True, index=True)
    region_tag = db.Column(db.String(80), nullable=True)

    is_resolved = db.Column(db.Boolean, nullable=False, default=False, index=True)
    is_pinned = db.Column(db.Boolean, nullable=False, default=False)
    upvotes_count = db.Column(db.Integer, nullable=False, default=0)
    replies_count = db.Column(db.Integer, nullable=False, default=0)

    author = db.relationship("User", foreign_keys=[author_id])
    replies = db.relationship(
        "CommunityReply",
        back_populates="post",
        cascade="all, delete-orphan",
        order_by="CommunityReply.created_at.asc(), CommunityReply.id.asc()",
    )

    def to_dict(self, include_replies: bool = False) -> dict:
        payload = {
            "id": self.id,
            "author_id": self.author_id,
            "author_name": self.author.full_name if self.author else None,
            "author_role": self.author.role if self.author else None,
            "category": self.category,
            "title": self.title,
            "body": self.body,
            "crop_tag": self.crop_tag,
            "region_tag": self.region_tag,
            "is_resolved": self.is_resolved,
            "is_pinned": self.is_pinned,
            "upvotes_count": self.upvotes_count,
            "replies_count": self.replies_count,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_replies:
            payload["replies"] = [r.to_dict() for r in self.replies]
        return payload


class CommunityReply(TimestampMixin, db.Model):
    """Reply posted inside a community discussion thread."""

    __tablename__ = "community_replies"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    post_id = db.Column(BIGINT_PK, db.ForeignKey("community_posts.id", ondelete="CASCADE"), nullable=False, index=True)
    author_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    body = db.Column(db.Text, nullable=False)
    is_verified_answer = db.Column(db.Boolean, nullable=False, default=False)
    upvotes_count = db.Column(db.Integer, nullable=False, default=0)

    post = db.relationship("CommunityPost", back_populates="replies")
    author = db.relationship("User", foreign_keys=[author_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "post_id": self.post_id,
            "author_id": self.author_id,
            "author_name": self.author.full_name if self.author else None,
            "author_role": self.author.role if self.author else None,
            "body": self.body,
            "is_verified_answer": self.is_verified_answer,
            "upvotes_count": self.upvotes_count,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class CommunityReaction(TimestampMixin, db.Model):
    """Single-user helpful upvote reaction on a community post."""

    __tablename__ = "community_reactions"
    __table_args__ = (db.UniqueConstraint("post_id", "user_id", name="uq_comm_react_post_user"),)

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    post_id = db.Column(BIGINT_PK, db.ForeignKey("community_posts.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
