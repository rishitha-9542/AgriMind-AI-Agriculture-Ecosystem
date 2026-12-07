"""ORM model for daily equipment rental field usage, fuel, and acreage logs."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class EquipmentUsageLog(TimestampMixin, db.Model):
    """Daily operator timesheet, fuel consumption, and acreage log during an equipment rental."""

    __tablename__ = "equipment_usage_logs"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    booking_id = db.Column(
        BIGINT_PK, db.ForeignKey("equipment_bookings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    equipment_id = db.Column(
        BIGINT_PK, db.ForeignKey("equipment_assets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    logged_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    work_date = db.Column(db.Date, nullable=False, index=True)
    operator_name = db.Column(db.String(120), nullable=False)
    hours_operated = db.Column(db.Numeric(6, 2), nullable=False)
    acres_covered = db.Column(db.Numeric(8, 2), nullable=False, default=0)
    fuel_consumed_liters = db.Column(db.Numeric(8, 2), nullable=False, default=0)
    start_meter = db.Column(db.Numeric(10, 1), nullable=True)
    end_meter = db.Column(db.Numeric(10, 1), nullable=True)
    task_notes = db.Column(db.Text, nullable=True)

    booking = db.relationship("EquipmentBooking", foreign_keys=[booking_id])
    equipment = db.relationship("EquipmentAsset", foreign_keys=[equipment_id])
    logged_by = db.relationship("User", foreign_keys=[logged_by_id])

    def to_dict(self) -> dict:
        hours = float(self.hours_operated)
        acres = float(self.acres_covered)
        fuel = float(self.fuel_consumed_liters)
        return {
            "id": self.id,
            "booking_id": self.booking_id,
            "booking_code": self.booking.booking_code if self.booking else None,
            "equipment_id": self.equipment_id,
            "equipment_name": self.equipment.name if self.equipment else None,
            "asset_code": self.equipment.asset_code if self.equipment else None,
            "logged_by_id": self.logged_by_id,
            "logged_by_name": self.logged_by.full_name if self.logged_by else None,
            "work_date": self.work_date.isoformat() if self.work_date else None,
            "operator_name": self.operator_name,
            "hours_operated": hours,
            "acres_covered": acres,
            "fuel_consumed_liters": fuel,
            "fuel_lph": round(fuel / hours, 2) if hours > 0 and fuel > 0 else 0.0,
            "start_meter": float(self.start_meter) if self.start_meter is not None else None,
            "end_meter": float(self.end_meter) if self.end_meter is not None else None,
            "task_notes": self.task_notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
