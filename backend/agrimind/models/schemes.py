"""ORM models for Government Schemes Catalog & Farmer Subsidy Applications."""

import json

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


def _parse_json_list(raw: str | None) -> list[str]:
    if not raw:
        return []
    try:
        val = json.loads(raw)
        return val if isinstance(val, list) else []
    except json.JSONDecodeError:
        return []


class GovernmentScheme(TimestampMixin, db.Model):
    """Government agriculture subsidy, insurance, or credit scheme definition."""

    __tablename__ = "government_schemes"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    created_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    scheme_code = db.Column(db.String(50), unique=True, nullable=False, index=True)
    title = db.Column(db.String(160), nullable=False)
    category = db.Column(db.String(40), nullable=False, default="income_support", index=True)
    ministry_or_agency = db.Column(db.String(140), nullable=False)
    state_scope = db.Column(db.String(80), nullable=False, default="All India", index=True)

    subsidy_pct = db.Column(db.Numeric(5, 2), nullable=True)
    max_benefit_amount = db.Column(db.Numeric(14, 2), nullable=True)
    min_land_acres = db.Column(db.Numeric(8, 2), nullable=False, default=0.0)
    max_land_acres = db.Column(db.Numeric(8, 2), nullable=True)

    required_irrigation_types_json = db.Column(db.Text, nullable=True)
    target_crops_json = db.Column(db.Text, nullable=True)
    required_documents_json = db.Column(db.Text, nullable=True)

    application_deadline = db.Column(db.Date, nullable=True, index=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    description = db.Column(db.Text, nullable=False)
    benefits_summary = db.Column(db.Text, nullable=True)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "scheme_code": self.scheme_code,
            "title": self.title,
            "category": self.category,
            "ministry_or_agency": self.ministry_or_agency,
            "state_scope": self.state_scope,
            "subsidy_pct": float(self.subsidy_pct) if self.subsidy_pct is not None else None,
            "max_benefit_amount": float(self.max_benefit_amount) if self.max_benefit_amount is not None else None,
            "min_land_acres": float(self.min_land_acres),
            "max_land_acres": float(self.max_land_acres) if self.max_land_acres is not None else None,
            "required_irrigation_types": _parse_json_list(self.required_irrigation_types_json),
            "target_crops": _parse_json_list(self.target_crops_json),
            "required_documents": _parse_json_list(self.required_documents_json),
            "application_deadline": self.application_deadline.isoformat() if self.application_deadline else None,
            "is_active": self.is_active,
            "description": self.description,
            "benefits_summary": self.benefits_summary,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
