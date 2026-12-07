"""Business logic service for Government Schemes & Subsidies Catalog."""

import json
import uuid

from agrimind.common.errors import ApiError
from agrimind.common.pagination import paginate_query
from agrimind.extensions import db
from agrimind.models.schemes import GovernmentScheme
from agrimind.models.user import User
from agrimind.repositories.schemes_repository import SchemeRepository
from agrimind.services.audit_service import AuditService

DEFAULT_AGRICULTURAL_SCHEMES = [
    {
        "scheme_code": "PM-KISAN",
        "title": "PM-KISAN Direct Farmer Income Support",
        "category": "income_support",
        "ministry_or_agency": "Ministry of Agriculture & Farmers Welfare",
        "state_scope": "All India",
        "max_benefit_amount": 6000.0,
        "min_land_acres": 0.1,
        "max_land_acres": 25.0,
        "required_documents": ["Aadhaar", "Land Ownership Record (7/12 / RoR)", "Bank Passbook"],
        "description": "Direct annual income supplement of Rs. 6,000 in three equal installments for landholding farmer families.",
        "benefits_summary": "Rs. 6,000/year DBT",
    },
    {
        "scheme_code": "PMKSY-PDMC",
        "title": "PMKSY Per Drop More Crop (Micro-Irrigation)",
        "category": "micro_irrigation",
        "ministry_or_agency": "Department of Agriculture & Cooperation",
        "state_scope": "All India",
        "subsidy_pct": 55.0,
        "max_benefit_amount": 75000.0,
        "min_land_acres": 0.5,
        "max_land_acres": 12.5,
        "required_irrigation_types": ["Drip", "Sprinkler"],
        "required_documents": ["Aadhaar", "Land RoR", "Drip Vendor Quotation"],
        "description": "Capital subsidy up to 55% for small & marginal farmers adopting Drip or Sprinkler micro-irrigation.",
        "benefits_summary": "Up to 55% capital subsidy on drip/sprinkler kits",
    },
    {
        "scheme_code": "PMFBY-CROP",
        "title": "Pradhan Mantri Fasal Bima Yojana (Crop Insurance)",
        "category": "crop_insurance",
        "ministry_or_agency": "Ministry of Agriculture & Farmers Welfare",
        "state_scope": "All India",
        "subsidy_pct": 85.0,
        "max_benefit_amount": 150000.0,
        "min_land_acres": 0.2,
        "target_crops": ["Wheat", "Rice", "Maize", "Soybean", "Cotton"],
        "required_documents": ["Sowing Certificate", "Land Record", "Bank Account"],
        "description": "Low-premium comprehensive yield insurance against drought, flood, hailstorm, and pest crop loss.",
        "benefits_summary": "1.5%-2% farmer premium share with subsidized claim payout",
    },
]


class SchemeCatalogService:
    """Manages public/admin government agricultural schemes catalog."""

    @classmethod
    def list_schemes(
        cls,
        page: int,
        per_page: int,
        category: str | None = None,
        state_scope: str | None = None,
        active_only: bool = True,
        search: str | None = None,
    ) -> dict:
        query = SchemeRepository.list_catalog_query(
            category=category, state_scope=state_scope, active_only=active_only, search=search
        )
        return paginate_query(query, lambda s: s.to_dict(), page, per_page)

    @classmethod
    def create_scheme(cls, user: User, data: dict) -> dict:
        code = (data.get("scheme_code") or f"SCH-{uuid.uuid4().hex[:6].upper()}").strip().upper()
        if SchemeRepository.get_by_code(code):
            raise ApiError("A government scheme with this code already exists.", status_code=409, code="SCHEME_CODE_EXISTS")

        scheme = GovernmentScheme(
            created_by_id=user.id,
            scheme_code=code,
            title=data["title"].strip(),
            category=data.get("category", "income_support"),
            ministry_or_agency=data["ministry_or_agency"].strip(),
            state_scope=data.get("state_scope", "All India").strip(),
            subsidy_pct=data.get("subsidy_pct"),
            max_benefit_amount=data.get("max_benefit_amount"),
            min_land_acres=data.get("min_land_acres", 0.0),
            max_land_acres=data.get("max_land_acres"),
            required_irrigation_types_json=json.dumps(data.get("required_irrigation_types") or []),
            target_crops_json=json.dumps(data.get("target_crops") or []),
            required_documents_json=json.dumps(data.get("required_documents") or []),
            application_deadline=data.get("application_deadline"),
            is_active=data.get("is_active", True),
            description=data["description"].strip(),
            benefits_summary=data.get("benefits_summary"),
        )
        db.session.add(scheme)
        db.session.flush()
        AuditService.log(
            action="government_scheme.create",
            entity_type="government_scheme",
            entity_id=scheme.id,
            actor=user,
            details={"scheme_code": scheme.scheme_code, "title": scheme.title},
        )
        db.session.commit()
        return scheme.to_dict()

    @classmethod
    def seed_defaults(cls, user: User) -> list[dict]:
        created = []
        for entry in DEFAULT_AGRICULTURAL_SCHEMES:
            existing = SchemeRepository.get_by_code(entry["scheme_code"])
            if not existing:
                created.append(cls.create_scheme(user, entry))
        return created

    @classmethod
    def get_scheme(cls, scheme_id: int) -> dict:
        scheme = SchemeRepository.get_by_id(scheme_id)
        if not scheme:
            raise ApiError("Government scheme not found.", status_code=404, code="SCHEME_NOT_FOUND")
        return scheme.to_dict()

    @classmethod
    def update_scheme(cls, user: User, scheme_id: int, data: dict) -> dict:
        scheme = SchemeRepository.get_by_id(scheme_id)
        if not scheme:
            raise ApiError("Government scheme not found.", status_code=404, code="SCHEME_NOT_FOUND")

        for field in (
            "title",
            "category",
            "state_scope",
            "subsidy_pct",
            "max_benefit_amount",
            "min_land_acres",
            "max_land_acres",
            "application_deadline",
            "is_active",
            "description",
            "benefits_summary",
        ):
            if field in data:
                setattr(scheme, field, data[field])

        if "required_irrigation_types" in data:
            scheme.required_irrigation_types_json = json.dumps(data["required_irrigation_types"])
        if "target_crops" in data:
            scheme.target_crops_json = json.dumps(data["target_crops"])
        if "required_documents" in data:
            scheme.required_documents_json = json.dumps(data["required_documents"])

        AuditService.log(
            action="government_scheme.update",
            entity_type="government_scheme",
            entity_id=scheme.id,
            actor=user,
            details={"updated_fields": sorted(data.keys())},
        )
        db.session.commit()
        return scheme.to_dict()

    @classmethod
    def delete_scheme(cls, user: User, scheme_id: int) -> None:
        scheme = SchemeRepository.get_by_id(scheme_id)
        if not scheme:
            raise ApiError("Government scheme not found.", status_code=404, code="SCHEME_NOT_FOUND")
        code = scheme.scheme_code
        db.session.delete(scheme)
        AuditService.log(
            action="government_scheme.delete",
            entity_type="government_scheme",
            entity_id=scheme_id,
            actor=user,
            details={"scheme_code": code},
        )
        db.session.commit()
