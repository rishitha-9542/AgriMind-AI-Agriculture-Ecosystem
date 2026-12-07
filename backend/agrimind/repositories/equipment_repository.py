"""Repository layer for Equipment Rental Catalog and Maintenance."""

from sqlalchemy import or_

from agrimind.extensions import db
from agrimind.models.equipment import EquipmentAsset, EquipmentMaintenanceLog


class EquipmentRepository:
    @staticmethod
    def get_by_id(asset_id: int) -> EquipmentAsset | None:
        return db.session.get(EquipmentAsset, asset_id)

    @staticmethod
    def get_by_code(asset_code: str) -> EquipmentAsset | None:
        return EquipmentAsset.query.filter_by(asset_code=asset_code).first()

    @staticmethod
    def list_catalog_query(
        owner_id: int | None = None,
        category: str | None = None,
        availability_status: str | None = None,
        district: str | None = None,
        max_daily_rate: float | None = None,
        search: str | None = None,
    ):
        query = EquipmentAsset.query
        if owner_id is not None:
            query = query.filter(EquipmentAsset.owner_id == owner_id)
        if category:
            query = query.filter(EquipmentAsset.category == category.strip())
        if availability_status:
            query = query.filter(EquipmentAsset.availability_status == availability_status.strip())
        if district:
            query = query.filter(EquipmentAsset.location_district.ilike(f"%{district.strip()}%"))
        if max_daily_rate is not None:
            query = query.filter(EquipmentAsset.daily_rate <= max_daily_rate)
        if search:
            term = f"%{search.strip()}%"
            query = query.filter(
                or_(
                    EquipmentAsset.asset_code.ilike(term),
                    EquipmentAsset.name.ilike(term),
                    EquipmentAsset.brand.ilike(term),
                    EquipmentAsset.model_number.ilike(term),
                )
            )
        return query.order_by(EquipmentAsset.created_at.desc(), EquipmentAsset.id.desc())

    @staticmethod
    def list_maintenance_query(equipment_id: int):
        return EquipmentMaintenanceLog.query.filter_by(equipment_id=equipment_id).order_by(
            EquipmentMaintenanceLog.service_date.desc(), EquipmentMaintenanceLog.id.desc()
        )
