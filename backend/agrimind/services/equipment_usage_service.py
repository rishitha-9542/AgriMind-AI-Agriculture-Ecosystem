"""Service logic for Equipment daily field usage timesheets, fleet utilization ROI, and invoice CSV export."""

import csv
from decimal import Decimal
import io

from agrimind.common.errors import ApiError
from agrimind.common.pagination import paginate_query
from agrimind.extensions import db
from agrimind.models.equipment import (
    EquipmentAsset,
    EquipmentBooking,
    EquipmentMaintenanceLog,
    EquipmentRentalSettlement,
)
from agrimind.models.equipment_usage import EquipmentUsageLog


class EquipmentUsageService:
    """Tracks equipment field hours, fuel economy, machine ROI, and invoice exports."""

    @staticmethod
    def record_usage(user, booking_id: int, payload: dict) -> dict:
        booking = db.session.get(EquipmentBooking, booking_id)
        if not booking:
            raise ApiError("Equipment booking not found.", status_code=404, code="BOOKING_NOT_FOUND")
        if user.role != "admin" and booking.renter_id != user.id and booking.owner_id != user.id:
            raise ApiError("Only booking participants or Admin can log field usage.", status_code=403, code="FORBIDDEN")
        if booking.status not in ("approved", "active"):
            raise ApiError("Usage can only be logged on approved or active bookings.", status_code=409, code="INVALID_BOOKING_STATUS")

        start_m = payload.get("start_meter")
        end_m = payload.get("end_meter")
        if start_m is not None and end_m is not None and end_m < start_m:
            raise ApiError("End meter reading cannot be less than start meter.", status_code=400, code="INVALID_METER")

        log = EquipmentUsageLog(
            booking_id=booking.id,
            equipment_id=booking.equipment_id,
            logged_by_id=user.id,
            work_date=payload["work_date"],
            operator_name=payload["operator_name"].strip(),
            hours_operated=Decimal(str(payload["hours_operated"])),
            acres_covered=Decimal(str(payload.get("acres_covered", 0))),
            fuel_consumed_liters=Decimal(str(payload.get("fuel_consumed_liters", 0))),
            start_meter=Decimal(str(start_m)) if start_m is not None else None,
            end_meter=Decimal(str(end_m)) if end_m is not None else None,
            task_notes=payload.get("task_notes"),
        )
        db.session.add(log)

        if end_m is not None and booking.equipment:
            if float(booking.equipment.hour_meter_reading or 0) < end_m:
                booking.equipment.hour_meter_reading = Decimal(str(end_m))

        db.session.commit()
        return log.to_dict()

    @staticmethod
    def list_usage_logs(user, page: int, per_page: int, equipment_id: int | None = None, booking_id: int | None = None) -> dict:
        query = EquipmentUsageLog.query.join(EquipmentBooking, EquipmentUsageLog.booking_id == EquipmentBooking.id)
        if user.role not in ("admin", "field_officer"):
            query = query.filter(
                (EquipmentBooking.renter_id == user.id) | (EquipmentBooking.owner_id == user.id)
            )
        if equipment_id:
            query = query.filter(EquipmentUsageLog.equipment_id == equipment_id)
        if booking_id:
            query = query.filter(EquipmentUsageLog.booking_id == booking_id)
        query = query.order_by(EquipmentUsageLog.work_date.desc(), EquipmentUsageLog.id.desc())
        return paginate_query(query, lambda item: item.to_dict(), page, per_page)

    @staticmethod
    def get_utilization_report(user) -> list[dict]:
        assets_q = EquipmentAsset.query
        if user.role not in ("admin", "field_officer", "agronomist"):
            assets_q = assets_q.filter(EquipmentAsset.owner_id == user.id)
        assets = assets_q.order_by(EquipmentAsset.name.asc()).all()

        rows = []
        for asset in assets:
            logs = EquipmentUsageLog.query.filter(EquipmentUsageLog.equipment_id == asset.id).all()
            settlements = EquipmentRentalSettlement.query.filter(EquipmentRentalSettlement.equipment_id == asset.id).all()
            maint = EquipmentMaintenanceLog.query.filter(EquipmentMaintenanceLog.equipment_id == asset.id).all()
            bookings_count = EquipmentBooking.query.filter(
                EquipmentBooking.equipment_id == asset.id,
                EquipmentBooking.status.in_(("approved", "active", "completed")),
            ).count()

            total_hours = round(sum(float(entry.hours_operated) for entry in logs), 2)
            total_acres = round(sum(float(entry.acres_covered) for entry in logs), 2)
            total_fuel = round(sum(float(entry.fuel_consumed_liters) for entry in logs), 2)
            gross_revenue = round(sum(float(s.net_payable_amount) for s in settlements), 2)
            maint_cost = round(sum(float(m.cost_amount) for m in maint), 2)
            net_margin = round(gross_revenue - maint_cost, 2)

            rows.append(
                {
                    "equipment_id": asset.id,
                    "asset_code": asset.asset_code,
                    "equipment_name": asset.name,
                    "category": asset.category,
                    "bookings_count": bookings_count,
                    "logged_hours": total_hours,
                    "acres_covered": total_acres,
                    "fuel_liters": total_fuel,
                    "acres_per_hour": round(total_acres / total_hours, 2) if total_hours > 0 else 0.0,
                    "gross_rental_revenue": gross_revenue,
                    "maintenance_cost": maint_cost,
                    "net_equipment_profit": net_margin,
                }
            )
        return rows

    @staticmethod
    def export_settlement_invoice_csv(user, settlement_id: int) -> tuple[str, str]:
        settlement = db.session.get(EquipmentRentalSettlement, settlement_id)
        if not settlement:
            raise ApiError("Rental settlement not found.", status_code=404, code="SETTLEMENT_NOT_FOUND")
        if user.role != "admin" and settlement.renter_id != user.id and settlement.owner_id != user.id:
            raise ApiError("Access denied for this rental invoice.", status_code=403, code="FORBIDDEN")

        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["Field", "Value"])
        writer.writerow(["Invoice Number", settlement.invoice_number])
        writer.writerow(["Booking Code", settlement.booking.booking_code if settlement.booking else ""])
        writer.writerow(["Equipment", settlement.equipment.name if settlement.equipment else ""])
        writer.writerow(["Return Date", settlement.return_date.isoformat() if settlement.return_date else ""])
        writer.writerow(["Actual Hours Used", float(settlement.actual_hours_used)])
        writer.writerow(["Base Rental Charge", float(settlement.base_rental_charge)])
        writer.writerow(["Overtime Charge", float(settlement.overtime_charge)])
        writer.writerow(["Damage Fee", float(settlement.damage_fee)])
        writer.writerow(["Deposit Collected", float(settlement.deposit_collected)])
        writer.writerow(["Deposit Refunded", float(settlement.deposit_refunded)])
        writer.writerow(["Net Payable Amount", float(settlement.net_payable_amount)])
        writer.writerow(["Payment Method", settlement.payment_method])
        writer.writerow(["Settlement Status", settlement.settlement_status])
        return settlement.invoice_number, buf.getvalue()
