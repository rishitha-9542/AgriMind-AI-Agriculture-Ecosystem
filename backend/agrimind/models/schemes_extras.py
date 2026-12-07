"""ORM models for Farmer Scheme Bookmarks and Application Document Checklists."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class SchemeBookmark(TimestampMixin, db.Model):
    """Saved government scheme with optional reminder note for a user."""

    __tablename__ = "scheme_bookmarks"
    __table_args__ = (db.UniqueConstraint("user_id", "scheme_id", name="uq_scheme_bookmark_user_scheme"),)

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    user_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    scheme_id = db.Column(BIGINT_PK, db.ForeignKey("government_schemes.id", ondelete="CASCADE"), nullable=False, index=True)
    reminder_notes = db.Column(db.String(300), nullable=True)

    scheme = db.relationship("GovernmentScheme", foreign_keys=[scheme_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "scheme_id": self.scheme_id,
            "scheme_code": self.scheme.scheme_code if self.scheme else None,
            "scheme_title": self.scheme.title if self.scheme else None,
            "application_deadline": (
                self.scheme.application_deadline.isoformat()
                if self.scheme and self.scheme.application_deadline
                else None
            ),
            "reminder_notes": self.reminder_notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class SchemeDocumentCheck(TimestampMixin, db.Model):
    """Document verification status entry attached to a subsidy application."""

    __tablename__ = "scheme_document_checks"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    application_id = db.Column(
        BIGINT_PK, db.ForeignKey("scheme_applications.id", ondelete="CASCADE"), nullable=False, index=True
    )
    verified_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    document_name = db.Column(db.String(120), nullable=False)
    is_verified = db.Column(db.Boolean, nullable=False, default=True)
    notes = db.Column(db.String(300), nullable=True)

    application = db.relationship("SchemeApplication", foreign_keys=[application_id])
    verified_by = db.relationship("User", foreign_keys=[verified_by_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "application_id": self.application_id,
            "document_name": self.document_name,
            "is_verified": self.is_verified,
            "verified_by_name": self.verified_by.full_name if self.verified_by else None,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
