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


class SchemeApplication(TimestampMixin, db.Model):
    """Farmer subsidy/scheme application linked to a registered farm and scheme."""

    __tablename__ = "scheme_applications"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    scheme_id = db.Column(
        BIGINT_PK, db.ForeignKey("government_schemes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    applicant_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    reviewed_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    application_code = db.Column(db.String(50), unique=True, nullable=False, index=True)
    applied_date = db.Column(db.Date, nullable=False, index=True)
    requested_benefit_amount = db.Column(db.Numeric(14, 2), nullable=True)
    approved_amount = db.Column(db.Numeric(14, 2), nullable=True)
    eligibility_score = db.Column(db.Integer, nullable=False, default=100)
    eligibility_matched_notes = db.Column(db.Text, nullable=True)

    submitted_documents_json = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(30), nullable=False, default="submitted", index=True)
    reviewer_notes = db.Column(db.Text, nullable=True)
    reviewed_at = db.Column(db.DateTime, nullable=True)
    disbursed_at = db.Column(db.DateTime, nullable=True)
    notes = db.Column(db.Text, nullable=True)

    scheme = db.relationship("GovernmentScheme", foreign_keys=[scheme_id])
    applicant = db.relationship("User", foreign_keys=[applicant_id])
    farm = db.relationship("Farm", foreign_keys=[farm_id])
    reviewed_by = db.relationship("User", foreign_keys=[reviewed_by_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "scheme_id": self.scheme_id,
            "scheme_code": self.scheme.scheme_code if self.scheme else None,
            "scheme_title": self.scheme.title if self.scheme else None,
            "applicant_id": self.applicant_id,
            "applicant_name": self.applicant.full_name if self.applicant else None,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "reviewed_by_name": self.reviewed_by.full_name if self.reviewed_by else None,
            "application_code": self.application_code,
            "applied_date": self.applied_date.isoformat() if self.applied_date else None,
            "requested_benefit_amount": (
                float(self.requested_benefit_amount) if self.requested_benefit_amount is not None else None
            ),
            "approved_amount": float(self.approved_amount) if self.approved_amount is not None else None,
            "eligibility_score": self.eligibility_score,
            "eligibility_matched_notes": self.eligibility_matched_notes,
            "submitted_documents": _parse_json_list(self.submitted_documents_json),
            "status": self.status,
            "reviewer_notes": self.reviewer_notes,
            "reviewed_at": self.reviewed_at.isoformat() if self.reviewed_at else None,
            "disbursed_at": self.disbursed_at.isoformat() if self.disbursed_at else None,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
