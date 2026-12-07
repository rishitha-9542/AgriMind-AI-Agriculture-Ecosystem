"""Business logic service for Soil Testing CRUD and initial health rating."""

import uuid

from agrimind.common.errors import ApiError
from agrimind.common.pagination import paginate_query
from agrimind.extensions import db
from agrimind.models.soil import SoilTest
from agrimind.models.user import User
from agrimind.repositories.farm_repository import PlotRepository
from agrimind.repositories.soil_repository import SoilTestRepository
from agrimind.services.audit_service import AuditService
from agrimind.services.farm_service import FarmService


def compute_soil_health_rating(
    nitrogen: float,
    phosphorus: float,
    potassium: float,
    ph: float,
    ec_ds_m: float | None = None,
    organic_carbon_pct: float | None = None,
) -> str:
    """Compute a deterministic baseline soil health classification."""
    score = 0
    if 40 <= nitrogen <= 150:
        score += 2
    elif nitrogen >= 20:
        score += 1

    if 20 <= phosphorus <= 90:
        score += 2
    elif phosphorus >= 10:
        score += 1

    if 25 <= potassium <= 160:
        score += 2
    elif potassium >= 15:
        score += 1

    if 6.0 <= ph <= 7.5:
        score += 2
    elif 5.2 <= ph <= 8.2:
        score += 1

    if ec_ds_m is not None and ec_ds_m > 4.0:
        score -= 2
    if organic_carbon_pct is not None:
        if organic_carbon_pct >= 0.75:
            score += 1
        elif organic_carbon_pct < 0.4:
            score -= 1

    if score >= 7:
        return "optimal"
    if score >= 4:
        return "moderate"
    if score >= 2:
        return "deficient"
    return "critical"


class SoilTestService:
    @staticmethod
    def _ensure_write_access(user: User, farm) -> None:
        perms = set(user.permissions)
        if "farms:manage_all" in perms or "plots:manage_all" in perms:
            return
        if ("farms:manage_own" in perms or "plots:manage_own" in perms) and farm.owner_id == user.id:
            return
        if ("farms:manage_assigned" in perms or "plots:manage_assigned" in perms) and farm.assigned_officer_id == user.id:
            return
        if "plots:update_crop" in perms:
            return
        raise ApiError("You do not have permission to manage soil tests on this plot.", status_code=403, code="FORBIDDEN_SOIL_ACCESS")

    @classmethod
    def list_tests(
        cls,
        user: User,
        page: int,
        per_page: int,
        farm_id: int | None = None,
        plot_id: int | None = None,
        health_rating: str | None = None,
        testing_method: str | None = None,
        search: str | None = None,
    ) -> dict:
        query = SoilTestRepository.list_accessible_query(
            user_id=user.id,
            permissions=set(user.permissions),
            farm_id=farm_id,
            plot_id=plot_id,
            health_rating=health_rating,
            testing_method=testing_method,
            search=search,
        )
        return paginate_query(query, lambda item: item.to_dict(), page, per_page)

    @classmethod
    def create_test(cls, user: User, data: dict) -> dict:
        plot = PlotRepository.get_by_id(data["plot_id"])
        if not plot:
            raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
        cls._ensure_write_access(user, plot.farm)

        sample_code = (data.get("sample_code") or f"SOIL-{uuid.uuid4().hex[:6].upper()}").strip().upper()
        if SoilTestRepository.get_by_sample_code(sample_code):
            raise ApiError("A soil test with this sample code already exists.", status_code=409, code="SAMPLE_CODE_EXISTS")

        rating = compute_soil_health_rating(
            nitrogen=data["nitrogen_kg_ha"],
            phosphorus=data["phosphorus_kg_ha"],
            potassium=data["potassium_kg_ha"],
            ph=data["ph"],
            ec_ds_m=data.get("ec_ds_m"),
            organic_carbon_pct=data.get("organic_carbon_pct"),
        )

        record = SoilTest(
            farm_id=plot.farm_id,
            plot_id=plot.id,
            recorded_by_id=user.id,
            sample_code=sample_code,
            sample_date=data["sample_date"],
            sample_depth_cm=data.get("sample_depth_cm", 15.0),
            testing_method=data.get("testing_method", "lab"),
            nitrogen_kg_ha=data["nitrogen_kg_ha"],
            phosphorus_kg_ha=data["phosphorus_kg_ha"],
            potassium_kg_ha=data["potassium_kg_ha"],
            ph=data["ph"],
            ec_ds_m=data.get("ec_ds_m"),
            organic_carbon_pct=data.get("organic_carbon_pct"),
            moisture_pct=data.get("moisture_pct"),
            calcium_ppm=data.get("calcium_ppm"),
            magnesium_ppm=data.get("magnesium_ppm"),
            sulfur_ppm=data.get("sulfur_ppm"),
            zinc_ppm=data.get("zinc_ppm"),
            iron_ppm=data.get("iron_ppm"),
            boron_ppm=data.get("boron_ppm"),
            soil_texture=data.get("soil_texture") or plot.soil_type,
            health_rating=rating,
            notes=data.get("notes"),
        )
        db.session.add(record)
        db.session.flush()

        AuditService.log(
            action="soil_test.create",
            entity_type="soil_test",
            entity_id=record.id,
            actor=user,
            details={"sample_code": record.sample_code, "plot_id": plot.id, "health_rating": rating},
        )
        db.session.commit()
        return record.to_dict()

    @classmethod
    def get_test(cls, user: User, test_id: int) -> dict:
        record = SoilTestRepository.get_by_id(test_id)
        if not record:
            raise ApiError("Soil test not found.", status_code=404, code="SOIL_TEST_NOT_FOUND")
        FarmService._ensure_farm_read_access(user, record.farm)
        return record.to_dict()

    @classmethod
    def update_test(cls, user: User, test_id: int, data: dict) -> dict:
        record = SoilTestRepository.get_by_id(test_id)
        if not record:
            raise ApiError("Soil test not found.", status_code=404, code="SOIL_TEST_NOT_FOUND")
        cls._ensure_write_access(user, record.farm)

        for field in (
            "sample_date",
            "sample_depth_cm",
            "testing_method",
            "nitrogen_kg_ha",
            "phosphorus_kg_ha",
            "potassium_kg_ha",
            "ph",
            "ec_ds_m",
            "organic_carbon_pct",
            "moisture_pct",
            "calcium_ppm",
            "magnesium_ppm",
            "sulfur_ppm",
            "zinc_ppm",
            "iron_ppm",
            "boron_ppm",
            "soil_texture",
            "notes",
        ):
            if field in data:
                setattr(record, field, data[field])

        record.health_rating = compute_soil_health_rating(
            nitrogen=float(record.nitrogen_kg_ha),
            phosphorus=float(record.phosphorus_kg_ha),
            potassium=float(record.potassium_kg_ha),
            ph=float(record.ph),
            ec_ds_m=float(record.ec_ds_m) if record.ec_ds_m is not None else None,
            organic_carbon_pct=float(record.organic_carbon_pct) if record.organic_carbon_pct is not None else None,
        )

        AuditService.log(
            action="soil_test.update",
            entity_type="soil_test",
            entity_id=record.id,
            actor=user,
            details={"updated_fields": sorted(data.keys()), "health_rating": record.health_rating},
        )
        db.session.commit()
        return record.to_dict()

    @classmethod
    def delete_test(cls, user: User, test_id: int) -> None:
        record = SoilTestRepository.get_by_id(test_id)
        if not record:
            raise ApiError("Soil test not found.", status_code=404, code="SOIL_TEST_NOT_FOUND")
        perms = set(user.permissions)
        if "farms:manage_all" not in perms and not ("farms:manage_own" in perms and record.farm.owner_id == user.id):
            raise ApiError("Only the farm owner or an administrator can delete soil tests.", status_code=403, code="FORBIDDEN_SOIL_DELETE")

        sample_code = record.sample_code
        db.session.delete(record)
        AuditService.log(
            action="soil_test.delete",
            entity_type="soil_test",
            entity_id=test_id,
            actor=user,
            details={"sample_code": sample_code},
        )
        db.session.commit()
