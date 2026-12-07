"""Business logic service for Agricultural Equipment Catalog and Maintenance."""

import uuid

from agrimind.common.errors import ApiError
from agrimind.common.pagination import paginate_query
from agrimind.extensions import db
from agrimind.models.equipment import EquipmentAsset, EquipmentMaintenanceLog
from agrimind.models.user import User
from agrimind.repositories.equipment_repository import EquipmentRepository
from agrimind.repositories.farm_repository import FarmRepository
from agrimind.services.audit_service import AuditService


def _ensure_asset_owner_or_admin(user: User, asset: EquipmentAsset) -> None:
    perms = set(user.permissions)
    if "farms:manage_all" in perms or user.role == "admin":
        return
    if asset.owner_id == user.id:
        return
    raise ApiError("Only the equipment owner or an administrator can modify this asset.", status_code=403, code="FORBIDDEN_EQUIPMENT_OWNER")


class EquipmentCatalogService:
    """Manages equipment registration, catalog search, and service maintenance logs."""

    @classmethod
    def list_assets(
        cls,
        user: User,
        page: int,
        per_page: int,
        owner_only: bool = False,
        category: str | None = None,
        availability_status: str | None = None,
        district: str | None = None,
        max_daily_rate: float | None = None,
        search: str | None = None,
    ) -> dict:
        query = EquipmentRepository.list_catalog_query(
            owner_id=user.id if owner_only else None,
            category=category,
            availability_status=availability_status,
            district=district,
            max_daily_rate=max_daily_rate,
            search=search,
        )
        return paginate_query(query, lambda asset: asset.to_dict(), page, per_page)

    @classmethod
    def create_asset(cls, user: User, data: dict) -> dict:
        farm_id = data.get("farm_id")
        farm = None
        if farm_id is not None:
            farm = FarmRepository.get_by_id(farm_id)
            if not farm:
                raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
            perms = set(user.permissions)
            if "farms:manage_all" not in perms and farm.owner_id != user.id:
                raise ApiError("You can only register equipment under farms you own.", status_code=403, code="FORBIDDEN_FARM_ACCESS")

        asset_code = (data.get("asset_code") or f"EQP-{uuid.uuid4().hex[:6].upper()}").strip().upper()
        if EquipmentRepository.get_by_code(asset_code):
            raise ApiError("An equipment asset with this code already exists.", status_code=409, code="ASSET_CODE_EXISTS")

        asset = EquipmentAsset(
            owner_id=user.id,
            farm_id=farm_id,
            asset_code=asset_code,
            name=data["name"].strip(),
            category=data.get("category", "tractor"),
            brand=data.get("brand"),
            model_number=data.get("model_number"),
            manufacturing_year=data.get("manufacturing_year"),
            horsepower=data.get("horsepower"),
            fuel_type=data.get("fuel_type"),
            serial_number=data.get("serial_number"),
            hourly_rate=data["hourly_rate"],
            daily_rate=data["daily_rate"],
            security_deposit=data.get("security_deposit", 0.0),
            condition=data.get("condition", "good"),
            availability_status=data.get("availability_status", "available"),
            location_district=data.get("location_district") or (farm.district if farm else None),
            location_state=data.get("location_state") or (farm.state if farm else None),
            hour_meter_reading=data.get("hour_meter_reading", 0.0),
            operator_included=data.get("operator_included", False),
            description=data.get("description"),
        )
        db.session.add(asset)
        db.session.flush()

        AuditService.log(
            action="equipment_asset.create",
            entity_type="equipment_asset",
            entity_id=asset.id,
            actor=user,
            details={"asset_code": asset.asset_code, "category": asset.category, "daily_rate": float(asset.daily_rate)},
        )
        db.session.commit()
        return asset.to_dict()

    @classmethod
    def get_asset(cls, asset_id: int) -> dict:
        asset = EquipmentRepository.get_by_id(asset_id)
        if not asset:
            raise ApiError("Equipment asset not found.", status_code=404, code="EQUIPMENT_NOT_FOUND")
        return asset.to_dict()

    @classmethod
    def update_asset(cls, user: User, asset_id: int, data: dict) -> dict:
        asset = EquipmentRepository.get_by_id(asset_id)
        if not asset:
            raise ApiError("Equipment asset not found.", status_code=404, code="EQUIPMENT_NOT_FOUND")
        _ensure_asset_owner_or_admin(user, asset)

        for field in (
            "name",
            "category",
            "brand",
            "model_number",
            "hourly_rate",
            "daily_rate",
            "security_deposit",
            "condition",
            "availability_status",
            "location_district",
            "location_state",
            "hour_meter_reading",
            "operator_included",
            "description",
        ):
            if field in data:
                setattr(asset, field, data[field])

        AuditService.log(
            action="equipment_asset.update",
            entity_type="equipment_asset",
            entity_id=asset.id,
            actor=user,
            details={"updated_fields": sorted(data.keys())},
        )
        db.session.commit()
        return asset.to_dict()

    @classmethod
    def delete_asset(cls, user: User, asset_id: int) -> None:
        asset = EquipmentRepository.get_by_id(asset_id)
        if not asset:
            raise ApiError("Equipment asset not found.", status_code=404, code="EQUIPMENT_NOT_FOUND")
        _ensure_asset_owner_or_admin(user, asset)
        code = asset.asset_code
        db.session.delete(asset)
        AuditService.log(
            action="equipment_asset.delete",
            entity_type="equipment_asset",
            entity_id=asset_id,
            actor=user,
            details={"asset_code": code},
        )
        db.session.commit()

    @classmethod
    def list_maintenance(cls, asset_id: int, page: int, per_page: int) -> dict:
        asset = EquipmentRepository.get_by_id(asset_id)
        if not asset:
            raise ApiError("Equipment asset not found.", status_code=404, code="EQUIPMENT_NOT_FOUND")
        query = EquipmentRepository.list_maintenance_query(asset_id)
        return paginate_query(query, lambda log: log.to_dict(), page, per_page)

    @classmethod
    def log_maintenance(cls, user: User, asset_id: int, data: dict) -> dict:
        asset = EquipmentRepository.get_by_id(asset_id)
        if not asset:
            raise ApiError("Equipment asset not found.", status_code=404, code="EQUIPMENT_NOT_FOUND")
        _ensure_asset_owner_or_admin(user, asset)

        meter = data.get("meter_reading_at_service")
        if meter is not None and meter > float(asset.hour_meter_reading):
            asset.hour_meter_reading = meter
        asset.last_service_date = data["service_date"]
        if data.get("next_service_due_hours") is not None:
            asset.next_service_due_hours = data["next_service_due_hours"]
        if data.get("new_condition"):
            asset.condition = data["new_condition"]
        if data.get("new_availability_status"):
            asset.availability_status = data["new_availability_status"]

        log = EquipmentMaintenanceLog(
            equipment_id=asset.id,
            logged_by_id=user.id,
            service_date=data["service_date"],
            service_type=data["service_type"].strip(),
            cost_amount=data.get("cost_amount", 0.0),
            meter_reading_at_service=meter,
            notes=data.get("notes"),
        )
        db.session.add(log)
        db.session.flush()

        AuditService.log(
            action="equipment_maintenance.create",
            entity_type="equipment_asset",
            entity_id=asset.id,
            actor=user,
            details={"service_type": log.service_type, "cost_amount": float(log.cost_amount)},
        )
        db.session.commit()
        return {"asset": asset.to_dict(), "maintenance_log": log.to_dict()}
