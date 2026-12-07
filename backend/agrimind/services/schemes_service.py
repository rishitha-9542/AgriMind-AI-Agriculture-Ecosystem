"""Business logic service for Government Schemes & Subsidies Catalog."""

import json
import uuid

from agrimind.common.errors import ApiError
from agrimind.common.pagination import paginate_query
from agrimind.extensions import db
from agrimind.models.base import utcnow
from agrimind.models.farm import FarmPlot
from agrimind.models.schemes import GovernmentScheme, SchemeApplication, _parse_json_list
from agrimind.models.user import User
from agrimind.repositories.farm_repository import FarmRepository
from agrimind.repositories.schemes_repository import SchemeApplicationRepository, SchemeRepository
from agrimind.services.audit_service import AuditService
from agrimind.services.farm_service import FarmService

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


class SchemeEligibilityService:
    """Evaluates farmer farm attributes against government scheme rules and manages applications."""

    @classmethod
    def check_eligibility(cls, user: User, scheme_id: int, farm_id: int) -> dict:
        scheme = SchemeRepository.get_by_id(scheme_id)
        if not scheme:
            raise ApiError("Government scheme not found.", status_code=404, code="SCHEME_NOT_FOUND")
        farm = FarmRepository.get_by_id(farm_id)
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_read_access(user, farm)

        plots = FarmPlot.query.filter_by(farm_id=farm.id).all()
        acres = float(farm.total_area_acres)
        min_ac = float(scheme.min_land_acres or 0.0)
        max_ac = float(scheme.max_land_acres) if scheme.max_land_acres is not None else None

        reasons = []
        checks = []

        # 1. Active & deadline check
        today = utcnow().date()
        is_open = scheme.is_active and (scheme.application_deadline is None or scheme.application_deadline >= today)
        checks.append({"criterion": "scheme_active", "passed": is_open})
        if not is_open:
            reasons.append("Scheme is inactive or past application deadline.")

        # 2. Landholding bounds
        land_ok = acres >= min_ac and (max_ac is None or acres <= max_ac)
        checks.append({"criterion": "land_area_acres", "passed": land_ok, "farm_acres": acres})
        if not land_ok:
            reasons.append(f"Registered area ({acres} ac) outside scheme range ({min_ac}-{max_ac or '∞'} ac).")

        # 3. State eligibility
        state_ok = scheme.state_scope.lower() == "all india" or (
            farm.state and scheme.state_scope.lower() in farm.state.lower()
        )
        checks.append({"criterion": "state_scope", "passed": bool(state_ok)})
        if not state_ok:
            reasons.append(f"Scheme restricted to {scheme.state_scope} (farm in {farm.state}).")

        # 4. Irrigation method match (if specified)
        req_irr = {x.lower() for x in _parse_json_list(scheme.required_irrigation_types_json)}
        if req_irr:
            plot_irrs = {p.irrigation_type.lower() for p in plots if p.irrigation_type}
            irr_ok = bool(plot_irrs.intersection(req_irr))
            checks.append({"criterion": "irrigation_type", "passed": irr_ok})
            if not irr_ok:
                reasons.append(f"Requires one of irrigation types: {', '.join(sorted(req_irr))}.")

        # 5. Crop match (if specified)
        req_crops = {x.lower() for x in _parse_json_list(scheme.target_crops_json)}
        if req_crops:
            plot_crops = {p.current_crop.lower() for p in plots if p.current_crop}
            crop_ok = bool(plot_crops.intersection(req_crops))
            checks.append({"criterion": "target_crops", "passed": crop_ok})
            if not crop_ok:
                reasons.append(f"Targets crops: {', '.join(sorted(req_crops))}.")

        passed_count = sum(1 for c in checks if c["passed"])
        score = int(round((passed_count / max(1, len(checks))) * 100))

        return {
            "scheme_id": scheme.id,
            "scheme_code": scheme.scheme_code,
            "farm_id": farm.id,
            "farm_name": farm.name,
            "eligible": len(reasons) == 0,
            "eligibility_score": score,
            "checks": checks,
            "unmatched_reasons": reasons,
        }

    @classmethod
    def list_applications(cls, user: User, page: int, per_page: int, status: str | None = None, farm_id: int | None = None) -> dict:
        is_reviewer = "schemes:manage" in set(user.permissions)
        query = SchemeApplicationRepository.list_accessible_query(
            user_id=user.id, is_reviewer=is_reviewer, status=status, farm_id=farm_id
        )
        return paginate_query(query, lambda app_row: app_row.to_dict(), page, per_page)

    @classmethod
    def submit_application(cls, user: User, data: dict) -> dict:
        scheme = SchemeRepository.get_by_id(data["scheme_id"])
        if not scheme:
            raise ApiError("Government scheme not found.", status_code=404, code="SCHEME_NOT_FOUND")
        farm = FarmRepository.get_by_id(data["farm_id"])
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        if "farms:manage_all" not in set(user.permissions) and farm.owner_id != user.id:
            raise ApiError("You can only submit scheme applications for farms you own.", status_code=403, code="FORBIDDEN_FARM_ACCESS")

        if SchemeApplicationRepository.find_active_application(scheme.id, farm.id):
            raise ApiError("An active application already exists for this scheme and farm.", status_code=409, code="APPLICATION_EXISTS")

        eval_res = cls.check_eligibility(user, scheme.id, farm.id)
        if not eval_res["eligible"]:
            raise ApiError(
                "Farm does not meet eligibility criteria: " + "; ".join(eval_res["unmatched_reasons"]),
                status_code=400,
                code="NOT_ELIGIBLE",
            )

        requested = data.get("requested_benefit_amount")
        if requested is None and scheme.max_benefit_amount is not None:
            requested = float(scheme.max_benefit_amount)

        app_row = SchemeApplication(
            scheme_id=scheme.id,
            applicant_id=user.id,
            farm_id=farm.id,
            application_code=f"APP-{uuid.uuid4().hex[:6].upper()}",
            applied_date=utcnow().date(),
            requested_benefit_amount=requested,
            eligibility_score=eval_res["eligibility_score"],
            eligibility_matched_notes="All criteria matched.",
            submitted_documents_json=json.dumps(data.get("submitted_documents") or []),
            status="submitted",
            notes=data.get("notes"),
        )
        db.session.add(app_row)
        db.session.flush()
        AuditService.log(
            action="scheme_application.submit",
            entity_type="scheme_application",
            entity_id=app_row.id,
            actor=user,
            details={"application_code": app_row.application_code, "scheme_code": scheme.scheme_code, "farm_id": farm.id},
        )
        db.session.commit()
        return app_row.to_dict()

    @classmethod
    def review_application(cls, user: User, app_id: int, data: dict) -> dict:
        app_row = SchemeApplicationRepository.get_by_id(app_id)
        if not app_row:
            raise ApiError("Scheme application not found.", status_code=404, code="APPLICATION_NOT_FOUND")

        target_status = data["status"]
        app_row.status = target_status
        app_row.reviewed_by_id = user.id
        app_row.reviewed_at = utcnow()
        if data.get("reviewer_notes"):
            app_row.reviewer_notes = data["reviewer_notes"]
        if data.get("approved_amount") is not None:
            app_row.approved_amount = data["approved_amount"]
        if target_status == "disbursed":
            app_row.disbursed_at = utcnow()

        AuditService.log(
            action=f"scheme_application.{target_status}",
            entity_type="scheme_application",
            entity_id=app_row.id,
            actor=user,
            details={"application_code": app_row.application_code, "status": target_status},
        )
        db.session.commit()
        return app_row.to_dict()
