"""Business logic service for Equipment Availability checks and Booking Lifecycle."""

import uuid
from datetime import date

from agrimind.common.errors import ApiError
from agrimind.common.pagination import paginate_query
from agrimind.extensions import db
from agrimind.models.equipment import EquipmentBooking
from agrimind.models.user import User
from agrimind.repositories.equipment_repository import EquipmentBookingRepository, EquipmentRepository
from agrimind.repositories.farm_repository import FarmRepository, PlotRepository
from agrimind.services.audit_service import AuditService


def _compute_booking_quote(asset, rate_type: str, start_date: date, end_date: date, planned_hours: float | None) -> float:
    days = max(1, (end_date - start_date).days + 1)
    if rate_type == "hourly":
        hours = float(planned_hours or (days * 8.0))
        return round(hours * float(asset.hourly_rate), 2)
    return round(days * float(asset.daily_rate), 2)


class EquipmentBookingService:
    """Handles equipment booking conflict prevention, approvals, dispatches, and cancellations."""

    @classmethod
    def check_availability(
        cls,
        asset_id: int,
        start_date: date,
        end_date: date,
        rate_type: str = "daily",
        planned_hours: float | None = None,
    ) -> dict:
        asset = EquipmentRepository.get_by_id(asset_id)
        if not asset:
            raise ApiError("Equipment asset not found.", status_code=404, code="EQUIPMENT_NOT_FOUND")
        if end_date < start_date:
            raise ApiError("end_date must be on or after start_date.", status_code=422, code="VALIDATION_ERROR")

        conflicts = EquipmentBookingRepository.find_overlapping_bookings(asset_id, start_date, end_date)
        asset_blocked = asset.availability_status in ("maintenance", "retired")
        is_available = (not asset_blocked) and (len(conflicts) == 0)

        return {
            "equipment_id": asset.id,
            "asset_code": asset.asset_code,
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "is_available": is_available,
            "asset_status": asset.availability_status,
            "conflicting_bookings": [
                {
                    "booking_code": c.booking_code,
                    "start_date": c.start_date.isoformat(),
                    "end_date": c.end_date.isoformat(),
                    "status": c.status,
                }
                for c in conflicts
            ],
            "estimated_rental_amount": _compute_booking_quote(asset, rate_type, start_date, end_date, planned_hours),
            "security_deposit_required": float(asset.security_deposit),
        }

    @classmethod
    def list_bookings(
        cls,
        user: User,
        page: int,
        per_page: int,
        role_view: str | None = None,
        status: str | None = None,
        equipment_id: int | None = None,
    ) -> dict:
        is_admin = "farms:manage_all" in set(user.permissions) or user.role == "admin"
        query = EquipmentBookingRepository.list_user_bookings_query(
            user_id=user.id,
            is_admin=is_admin,
            role_view=role_view,
            status=status,
            equipment_id=equipment_id,
        )
        return paginate_query(query, lambda b: b.to_dict(), page, per_page)

    @classmethod
    def create_booking(cls, user: User, data: dict) -> dict:
        asset = EquipmentRepository.get_by_id(data["equipment_id"])
        if not asset:
            raise ApiError("Equipment asset not found.", status_code=404, code="EQUIPMENT_NOT_FOUND")
        if asset.availability_status in ("maintenance", "retired"):
            raise ApiError("Selected equipment is currently unavailable for booking.", status_code=409, code="EQUIPMENT_UNAVAILABLE")

        start_date = data["start_date"]
        end_date = data["end_date"]
        if end_date < start_date:
            raise ApiError("end_date must be on or after start_date.", status_code=422, code="VALIDATION_ERROR")

        conflicts = EquipmentBookingRepository.find_overlapping_bookings(asset.id, start_date, end_date)
        if conflicts:
            raise ApiError(
                f"Equipment already booked between {conflicts[0].start_date} and {conflicts[0].end_date}.",
                status_code=409,
                code="BOOKING_CONFLICT",
            )

        farm_id = data.get("farm_id")
        if farm_id is not None:
            farm = FarmRepository.get_by_id(farm_id)
            if not farm:
                raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
            if "farms:manage_all" not in set(user.permissions) and farm.owner_id != user.id:
                raise ApiError("Target farm is not owned by you.", status_code=403, code="FORBIDDEN_FARM_ACCESS")

        plot_id = data.get("plot_id")
        if plot_id is not None:
            plot = PlotRepository.get_by_id(plot_id)
            if not plot:
                raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
            if farm_id is not None and plot.farm_id != farm_id:
                raise ApiError("Plot belongs to a different farm.", status_code=400, code="PLOT_FARM_MISMATCH")

        rate_type = data.get("rate_type", "daily")
        planned_hours = data.get("planned_hours")
        estimated_amount = _compute_booking_quote(asset, rate_type, start_date, end_date, planned_hours)

        booking = EquipmentBooking(
            equipment_id=asset.id,
            renter_id=user.id,
            owner_id=asset.owner_id,
            farm_id=farm_id,
            plot_id=plot_id,
            booking_code=f"BKG-{uuid.uuid4().hex[:6].upper()}",
            rate_type=rate_type,
            start_date=start_date,
            end_date=end_date,
            planned_hours=planned_hours,
            estimated_rental_amount=estimated_amount,
            security_deposit_required=asset.security_deposit,
            operator_requested=data.get("operator_requested", False),
            status="requested",
            purpose_notes=data.get("purpose_notes"),
        )
        db.session.add(booking)
        db.session.flush()

        AuditService.log(
            action="equipment_booking.create",
            entity_type="equipment_booking",
            entity_id=booking.id,
            actor=user,
            details={"booking_code": booking.booking_code, "equipment_id": asset.id, "estimated_rental_amount": estimated_amount},
        )
        db.session.commit()
        return booking.to_dict()

    @staticmethod
    def _get_authorized_booking(user: User, booking_id: int, require_owner: bool = False) -> EquipmentBooking:
        booking = EquipmentBookingRepository.get_by_id(booking_id)
        if not booking:
            raise ApiError("Equipment booking not found.", status_code=404, code="BOOKING_NOT_FOUND")
        is_admin = "farms:manage_all" in set(user.permissions) or user.role == "admin"
        if require_owner and not is_admin and booking.owner_id != user.id:
            raise ApiError("Only the equipment owner or admin can perform this action.", status_code=403, code="FORBIDDEN_BOOKING_ACTION")
        if not require_owner and not is_admin and user.id not in (booking.owner_id, booking.renter_id):
            raise ApiError("You do not have access to this booking.", status_code=403, code="FORBIDDEN_BOOKING_ACCESS")
        return booking

    @classmethod
    def get_booking(cls, user: User, booking_id: int) -> dict:
        return cls._get_authorized_booking(user, booking_id).to_dict()

    @classmethod
    def approve_booking(cls, user: User, booking_id: int) -> dict:
        booking = cls._get_authorized_booking(user, booking_id, require_owner=True)
        if booking.status != "requested":
            raise ApiError("Only requested bookings can be approved.", status_code=400, code="INVALID_BOOKING_STATE")

        conflicts = EquipmentBookingRepository.find_overlapping_bookings(
            booking.equipment_id, booking.start_date, booking.end_date, exclude_booking_id=booking.id
        )
        if conflicts:
            raise ApiError("Conflicting booking already approved for these dates.", status_code=409, code="BOOKING_CONFLICT")

        booking.status = "approved"
        booking.approved_by_id = user.id
        if booking.equipment.availability_status == "available":
            booking.equipment.availability_status = "booked"

        AuditService.log(
            action="equipment_booking.approve",
            entity_type="equipment_booking",
            entity_id=booking.id,
            actor=user,
            details={"booking_code": booking.booking_code},
        )
        db.session.commit()
        return booking.to_dict()

    @classmethod
    def reject_booking(cls, user: User, booking_id: int, reason: str | None = None) -> dict:
        booking = cls._get_authorized_booking(user, booking_id, require_owner=True)
        if booking.status != "requested":
            raise ApiError("Only requested bookings can be rejected.", status_code=400, code="INVALID_BOOKING_STATE")
        booking.status = "rejected"
        booking.rejection_reason = reason
        AuditService.log(
            action="equipment_booking.reject",
            entity_type="equipment_booking",
            entity_id=booking.id,
            actor=user,
            details={"booking_code": booking.booking_code, "reason": reason},
        )
        db.session.commit()
        return booking.to_dict()

    @classmethod
    def dispatch_booking(cls, user: User, booking_id: int, start_meter_reading: float | None = None) -> dict:
        booking = cls._get_authorized_booking(user, booking_id, require_owner=True)
        if booking.status != "approved":
            raise ApiError("Only approved bookings can be dispatched.", status_code=400, code="INVALID_BOOKING_STATE")
        booking.status = "active"
        booking.start_meter_reading = (
            start_meter_reading if start_meter_reading is not None else booking.equipment.hour_meter_reading
        )
        booking.equipment.availability_status = "rented_out"
        AuditService.log(
            action="equipment_booking.dispatch",
            entity_type="equipment_booking",
            entity_id=booking.id,
            actor=user,
            details={"booking_code": booking.booking_code, "start_meter_reading": float(booking.start_meter_reading)},
        )
        db.session.commit()
        return booking.to_dict()

    @classmethod
    def cancel_booking(cls, user: User, booking_id: int, reason: str | None = None) -> dict:
        booking = cls._get_authorized_booking(user, booking_id)
        if booking.status not in ("requested", "approved"):
            raise ApiError("Only requested or approved bookings can be cancelled.", status_code=400, code="INVALID_BOOKING_STATE")
        booking.status = "cancelled"
        booking.rejection_reason = reason
        if booking.equipment.availability_status == "booked":
            booking.equipment.availability_status = "available"
        AuditService.log(
            action="equipment_booking.cancel",
            entity_type="equipment_booking",
            entity_id=booking.id,
            actor=user,
            details={"booking_code": booking.booking_code},
        )
        db.session.commit()
        return booking.to_dict()
