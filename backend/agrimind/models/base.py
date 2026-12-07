"""Shared model mixins and cross-dialect column helpers."""

from datetime import datetime, timezone

from agrimind.extensions import db


def utcnow() -> datetime:
    """Return timezone-naive UTC datetime compatible with MySQL DATETIME."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


BIGINT_PK = db.BigInteger().with_variant(db.Integer, "sqlite")


class TimestampMixin:
    """Adds created_at and updated_at columns to SQLAlchemy models."""

    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)
