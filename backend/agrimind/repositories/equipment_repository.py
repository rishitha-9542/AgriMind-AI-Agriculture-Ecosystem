"""Repository layer for Equipment Rental Catalog and Maintenance."""

from datetime import date

from sqlalchemy import or_

from agrimind.extensions import db
from agrimind.models.equipment import (
    EquipmentAsset,
    EquipmentBooking,
    EquipmentMaintenanceLog,
    EquipmentRentalSettlement,
)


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


class EquipmentBookingRepository:
    @staticmethod
    def get_by_id(booking_id: int) -> EquipmentBooking | None:
        return db.session.get(EquipmentBooking, booking_id)

    @staticmethod
    def find_overlapping_bookings(equipment_id: int, start_date: date, end_date: date, exclude_booking_id: int | None = None):
        query = EquipmentBooking.query.filter(
            EquipmentBooking.equipment_id == equipment_id,
            EquipmentBooking.status.in_(("approved", "active")),
            EquipmentBooking.start_date <= end_date,
            EquipmentBooking.end_date >= start_date,
        )
        if exclude_booking_id is not None:
            query = query.filter(EquipmentBooking.id != exclude_booking_id)
        return query.order_by(EquipmentBooking.start_date.asc()).all()

    @staticmethod
    def list_user_bookings_query(
        user_id: int,
        is_admin: bool = False,
        role_view: str | None = None,
        status: str | None = None,
        equipment_id: int | None = None,
    ):
        query = EquipmentBooking.query
        if is_admin and role_view == "all":
            pass
        elif role_view == "owner":
            query = query.filter(EquipmentBooking.owner_id == user_id)
        elif role_view == "renter":
            query = query.filter(EquipmentBooking.renter_id == user_id)
        elif not is_admin:
            query = query.filter(or_(EquipmentBooking.renter_id == user_id, EquipmentBooking.owner_id == user_id))

        if status:
            query = query.filter(EquipmentBooking.status == status.strip())
        if equipment_id is not None:
            query = query.filter(EquipmentBooking.equipment_id == equipment_id)
        return query.order_by(EquipmentBooking.start_date.desc(), EquipmentBooking.id.desc())


class EquipmentSettlementRepository:
    @staticmethod
    def list_user_settlements_query(user_id: int, is_admin: bool = False):
        query = EquipmentRentalSettlement.query
        if not is_admin:
            query = query.filter(
                or_(EquipmentRentalSettlement.renter_id == user_id, EquipmentRentalSettlement.owner_id == user_id)
            )
        return query.order_by(EquipmentRentalSettlement.return_date.desc(), EquipmentRentalSettlement.id.desc())
