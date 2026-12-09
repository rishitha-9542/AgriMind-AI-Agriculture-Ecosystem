"""Phase 10 Protected Cultivation, Polyhouse & Hydroponics ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class PolyhouseBay(TimestampMixin, db.Model):
    """Controlled-environment polyhouse / net-house / hydroponic bay."""

    __tablename__ = "polyhouse_bays"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    bay_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    structure_type = db.Column(db.String(40), nullable=False, default="naturally_ventilated_polyhouse")
    area_sqm = db.Column(db.Numeric(10, 2), nullable=False)
    active_crop = db.Column(db.String(80), nullable=False)
    growing_medium = db.Column(db.String(40), nullable=False, default="cocopeat_slab")
    target_ec_ds_m = db.Column(db.Numeric(4, 2), nullable=False, default=2.2)
    target_ph = db.Column(db.Numeric(4, 2), nullable=False, default=5.9)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "bay_code": self.bay_code,
            "structure_type": self.structure_type,
            "area_sqm": float(self.area_sqm),
            "active_crop": self.active_crop,
            "growing_medium": self.growing_medium,
            "target_ec_ds_m": float(self.target_ec_ds_m),
            "target_ph": float(self.target_ph),
        }


class HydroponicNutrientDose(TimestampMixin, db.Model):
    """Reservoir EC/pH feedback & A/B stock solution dosing log."""

    __tablename__ = "hydroponic_nutrient_doses"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    bay_id = db.Column(BIGINT_PK, db.ForeignKey("polyhouse_bays.id", ondelete="CASCADE"), nullable=False, index=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    measured_ec_ds_m = db.Column(db.Numeric(4, 2), nullable=False)
    measured_ph = db.Column(db.Numeric(4, 2), nullable=False)
    inside_temp_c = db.Column(db.Numeric(5, 2), nullable=False)
    inside_rh_pct = db.Column(db.Numeric(5, 2), nullable=False)
    vpd_kpa = db.Column(db.Numeric(5, 3), nullable=False)
    stock_a_b_dose_ml = db.Column(db.Numeric(8, 2), nullable=False)
    acid_base_adjust_ml = db.Column(db.Numeric(8, 2), nullable=False)
    actuator_commands_json = db.Column(db.JSON, nullable=False, default=list)

    bay = db.relationship("PolyhouseBay", foreign_keys=[bay_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "bay_id": self.bay_id,
            "bay_code": self.bay.bay_code if self.bay else None,
            "farm_id": self.farm_id,
            "measured_ec_ds_m": float(self.measured_ec_ds_m),
            "measured_ph": float(self.measured_ph),
            "inside_temp_c": float(self.inside_temp_c),
            "inside_rh_pct": float(self.inside_rh_pct),
            "vpd_kpa": float(self.vpd_kpa),
            "stock_a_b_dose_ml": float(self.stock_a_b_dose_ml),
            "acid_base_adjust_ml": float(self.acid_base_adjust_ml),
            "actuator_commands": self.actuator_commands_json or [],
        }
