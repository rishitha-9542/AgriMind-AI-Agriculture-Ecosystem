"""Phase 10 Custom Hiring Center (CHC) & Drone-as-a-Service Fleet ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class ChcServiceCenter(TimestampMixin, db.Model):
    """FPO / village-level Custom Hiring Center machinery & drone service hub."""

    __tablename__ = "chc_service_centers"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    managed_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    hub_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    center_name = db.Column(db.String(140), nullable=False)
    district = db.Column(db.String(80), nullable=False)
    service_radius_km = db.Column(db.Numeric(6, 2), nullable=False, default=25.0)
    drone_units = db.Column(db.Integer, nullable=False, default=2)
    tractor_units = db.Column(db.Integer, nullable=False, default=4)
    subsidy_scheme_code = db.Column(db.String(40), nullable=False, default="SMAM-CHC")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "hub_code": self.hub_code,
            "center_name": self.center_name,
            "district": self.district,
            "service_radius_km": float(self.service_radius_km),
            "drone_units": self.drone_units,
            "tractor_units": self.tractor_units,
            "subsidy_scheme_code": self.subsidy_scheme_code,
        }


class ChcOperatorDispatch(TimestampMixin, db.Model):
    """Field machinery / drone-spray job order with operator assignment & area-acreage billing."""

    __tablename__ = "chc_operator_dispatches"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    center_id = db.Column(BIGINT_PK, db.ForeignKey("chc_service_centers.id", ondelete="CASCADE"), nullable=False, index=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    requested_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    dispatch_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    service_type = db.Column(db.String(60), nullable=False)  # drone_spray, combine_harvest, laser_levelling, zero_till_sowing
    operator_name = db.Column(db.String(100), nullable=False)
    scheduled_date = db.Column(db.Date, nullable=False, index=True)
    acres_serviced = db.Column(db.Numeric(8, 2), nullable=False)
    rate_per_acre_inr = db.Column(db.Numeric(8, 2), nullable=False)
    total_fee_inr = db.Column(db.Numeric(12, 2), nullable=False)
    status = db.Column(db.String(30), nullable=False, default="scheduled", index=True)

    center = db.relationship("ChcServiceCenter", foreign_keys=[center_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "center_id": self.center_id,
            "center_name": self.center.center_name if self.center else None,
            "farm_id": self.farm_id,
            "dispatch_code": self.dispatch_code,
            "service_type": self.service_type,
            "operator_name": self.operator_name,
            "scheduled_date": self.scheduled_date.isoformat() if self.scheduled_date else None,
            "acres_serviced": float(self.acres_serviced),
            "rate_per_acre_inr": float(self.rate_per_acre_inr),
            "total_fee_inr": float(self.total_fee_inr),
            "status": self.status,
        }
