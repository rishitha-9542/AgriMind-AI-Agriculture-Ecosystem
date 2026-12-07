"""ORM models for Agricultural Equipment Assets and Maintenance Logs."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class EquipmentAsset(TimestampMixin, db.Model):
    """Rentable agricultural machinery or field equipment registered by a farm owner or admin."""

    __tablename__ = "equipment_assets"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    owner_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="SET NULL"), nullable=True, index=True)

    asset_code = db.Column(db.String(50), unique=True, nullable=False, index=True)
    name = db.Column(db.String(140), nullable=False, index=True)
    category = db.Column(db.String(40), nullable=False, default="tractor", index=True)
    brand = db.Column(db.String(80), nullable=True)
    model_number = db.Column(db.String(80), nullable=True)
    manufacturing_year = db.Column(db.Integer, nullable=True)
    horsepower = db.Column(db.Numeric(6, 1), nullable=True)
    fuel_type = db.Column(db.String(40), nullable=True)
    serial_number = db.Column(db.String(80), nullable=True)

    hourly_rate = db.Column(db.Numeric(10, 2), nullable=False)
    daily_rate = db.Column(db.Numeric(10, 2), nullable=False)
    security_deposit = db.Column(db.Numeric(10, 2), nullable=False, default=0)

    condition = db.Column(db.String(30), nullable=False, default="good")
    availability_status = db.Column(db.String(30), nullable=False, default="available", index=True)
    location_district = db.Column(db.String(80), nullable=True, index=True)
    location_state = db.Column(db.String(80), nullable=True)
    hour_meter_reading = db.Column(db.Numeric(10, 1), nullable=False, default=0)
    last_service_date = db.Column(db.Date, nullable=True)
    next_service_due_hours = db.Column(db.Numeric(10, 1), nullable=True)
    operator_included = db.Column(db.Boolean, nullable=False, default=False)
    description = db.Column(db.Text, nullable=True)

    owner = db.relationship("User", foreign_keys=[owner_id])
    farm = db.relationship("Farm", foreign_keys=[farm_id])
    maintenance_logs = db.relationship(
        "EquipmentMaintenanceLog",
        back_populates="equipment",
        cascade="all, delete-orphan",
        order_by="EquipmentMaintenanceLog.service_date.desc()",
    )

    def to_dict(self) -> dict:
        needs_maintenance = self.condition in ("maintenance_required", "out_of_service") or self.availability_status == "maintenance"
        return {
            "id": self.id,
            "owner_id": self.owner_id,
            "owner_name": self.owner.full_name if self.owner else None,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "asset_code": self.asset_code,
            "name": self.name,
            "category": self.category,
            "brand": self.brand,
            "model_number": self.model_number,
            "manufacturing_year": self.manufacturing_year,
            "horsepower": float(self.horsepower) if self.horsepower is not None else None,
            "fuel_type": self.fuel_type,
            "serial_number": self.serial_number,
            "hourly_rate": float(self.hourly_rate),
            "daily_rate": float(self.daily_rate),
            "security_deposit": float(self.security_deposit),
            "condition": self.condition,
            "availability_status": self.availability_status,
            "needs_maintenance": needs_maintenance,
            "location_district": self.location_district,
            "location_state": self.location_state,
            "hour_meter_reading": float(self.hour_meter_reading),
            "last_service_date": self.last_service_date.isoformat() if self.last_service_date else None,
            "next_service_due_hours": float(self.next_service_due_hours) if self.next_service_due_hours is not None else None,
            "operator_included": self.operator_included,
            "description": self.description,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class EquipmentMaintenanceLog(TimestampMixin, db.Model):
    """Service and inspection record attached to an equipment asset."""

    __tablename__ = "equipment_maintenance_logs"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    equipment_id = db.Column(
        BIGINT_PK, db.ForeignKey("equipment_assets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    logged_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    service_date = db.Column(db.Date, nullable=False, index=True)
    service_type = db.Column(db.String(60), nullable=False)
    cost_amount = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    meter_reading_at_service = db.Column(db.Numeric(10, 1), nullable=True)
    notes = db.Column(db.Text, nullable=True)

    equipment = db.relationship("EquipmentAsset", back_populates="maintenance_logs")
    logged_by = db.relationship("User", foreign_keys=[logged_by_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "equipment_id": self.equipment_id,
            "asset_code": self.equipment.asset_code if self.equipment else None,
            "logged_by_id": self.logged_by_id,
            "logged_by_name": self.logged_by.full_name if self.logged_by else None,
            "service_date": self.service_date.isoformat() if self.service_date else None,
            "service_type": self.service_type,
            "cost_amount": float(self.cost_amount),
            "meter_reading_at_service": (
                float(self.meter_reading_at_service) if self.meter_reading_at_service is not None else None
            ),
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class EquipmentBooking(TimestampMixin, db.Model):
    """Reservation & rental agreement between an equipment owner and a renter farmer."""

    __tablename__ = "equipment_bookings"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    equipment_id = db.Column(
        BIGINT_PK, db.ForeignKey("equipment_assets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    renter_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    owner_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="SET NULL"), nullable=True, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="SET NULL"), nullable=True, index=True)
    approved_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    booking_code = db.Column(db.String(50), unique=True, nullable=False, index=True)
    rate_type = db.Column(db.String(20), nullable=False, default="daily")
    start_date = db.Column(db.Date, nullable=False, index=True)
    end_date = db.Column(db.Date, nullable=False, index=True)
    planned_hours = db.Column(db.Numeric(8, 1), nullable=True)

    estimated_rental_amount = db.Column(db.Numeric(12, 2), nullable=False)
    security_deposit_required = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    operator_requested = db.Column(db.Boolean, nullable=False, default=False)

    status = db.Column(db.String(30), nullable=False, default="requested", index=True)
    start_meter_reading = db.Column(db.Numeric(10, 1), nullable=True)
    purpose_notes = db.Column(db.Text, nullable=True)
    rejection_reason = db.Column(db.Text, nullable=True)

    equipment = db.relationship("EquipmentAsset", foreign_keys=[equipment_id])
    renter = db.relationship("User", foreign_keys=[renter_id])
    owner = db.relationship("User", foreign_keys=[owner_id])
    farm = db.relationship("Farm", foreign_keys=[farm_id])
    plot = db.relationship("FarmPlot", foreign_keys=[plot_id])
    approved_by = db.relationship("User", foreign_keys=[approved_by_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "equipment_id": self.equipment_id,
            "equipment_name": self.equipment.name if self.equipment else None,
            "asset_code": self.equipment.asset_code if self.equipment else None,
            "renter_id": self.renter_id,
            "renter_name": self.renter.full_name if self.renter else None,
            "owner_id": self.owner_id,
            "owner_name": self.owner.full_name if self.owner else None,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "plot_id": self.plot_id,
            "plot_name": self.plot.name if self.plot else None,
            "approved_by_id": self.approved_by_id,
            "booking_code": self.booking_code,
            "rate_type": self.rate_type,
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "end_date": self.end_date.isoformat() if self.end_date else None,
            "planned_hours": float(self.planned_hours) if self.planned_hours is not None else None,
            "estimated_rental_amount": float(self.estimated_rental_amount),
            "security_deposit_required": float(self.security_deposit_required),
            "operator_requested": self.operator_requested,
            "status": self.status,
            "start_meter_reading": float(self.start_meter_reading) if self.start_meter_reading is not None else None,
            "purpose_notes": self.purpose_notes,
            "rejection_reason": self.rejection_reason,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class EquipmentRentalSettlement(TimestampMixin, db.Model):
    """Return inspection, hour-meter settlement, deposit reconciliation, and rental payment."""

    __tablename__ = "equipment_settlements"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    booking_id = db.Column(
        BIGINT_PK, db.ForeignKey("equipment_bookings.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    equipment_id = db.Column(
        BIGINT_PK, db.ForeignKey("equipment_assets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    renter_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    owner_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    inspected_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    invoice_number = db.Column(db.String(50), unique=True, nullable=False, index=True)
    return_date = db.Column(db.Date, nullable=False, index=True)
    end_meter_reading = db.Column(db.Numeric(10, 1), nullable=True)
    actual_hours_used = db.Column(db.Numeric(8, 1), nullable=False, default=0)

    base_rental_charge = db.Column(db.Numeric(12, 2), nullable=False)
    overtime_charge = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    damage_fee = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    deposit_collected = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    deposit_refunded = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    net_payable_amount = db.Column(db.Numeric(12, 2), nullable=False)
    amount_paid = db.Column(db.Numeric(12, 2), nullable=False, default=0)

    payment_method = db.Column(db.String(30), nullable=False, default="upi")
    payment_reference = db.Column(db.String(100), nullable=True)
    settlement_status = db.Column(db.String(30), nullable=False, default="settled", index=True)
    return_condition = db.Column(db.String(30), nullable=False, default="good")
    inspection_notes = db.Column(db.Text, nullable=True)

    booking = db.relationship("EquipmentBooking", foreign_keys=[booking_id])
    equipment = db.relationship("EquipmentAsset", foreign_keys=[equipment_id])
    renter = db.relationship("User", foreign_keys=[renter_id])
    owner = db.relationship("User", foreign_keys=[owner_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "booking_id": self.booking_id,
            "booking_code": self.booking.booking_code if self.booking else None,
            "equipment_id": self.equipment_id,
            "equipment_name": self.equipment.name if self.equipment else None,
            "renter_id": self.renter_id,
            "renter_name": self.renter.full_name if self.renter else None,
            "owner_id": self.owner_id,
            "owner_name": self.owner.full_name if self.owner else None,
            "invoice_number": self.invoice_number,
            "return_date": self.return_date.isoformat() if self.return_date else None,
            "end_meter_reading": float(self.end_meter_reading) if self.end_meter_reading is not None else None,
            "actual_hours_used": float(self.actual_hours_used),
            "base_rental_charge": float(self.base_rental_charge),
            "overtime_charge": float(self.overtime_charge),
            "damage_fee": float(self.damage_fee),
            "deposit_collected": float(self.deposit_collected),
            "deposit_refunded": float(self.deposit_refunded),
            "net_payable_amount": float(self.net_payable_amount),
            "amount_paid": float(self.amount_paid),
            "payment_method": self.payment_method,
            "payment_reference": self.payment_reference,
            "settlement_status": self.settlement_status,
            "return_condition": self.return_condition,
            "inspection_notes": self.inspection_notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
