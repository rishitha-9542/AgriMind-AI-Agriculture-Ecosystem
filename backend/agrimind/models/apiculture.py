"""Phase 10 Apiculture, Pollination Contracts & Honey Traceability ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class ApiaryColony(TimestampMixin, db.Model):
    """Managed honeybee apiary colony box registered on a farm."""

    __tablename__ = "apiary_colonies"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    managed_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    colony_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    species = db.Column(db.String(60), nullable=False, default="Apis mellifera")
    box_count = db.Column(db.Integer, nullable=False, default=10)
    queen_age_months = db.Column(db.Integer, nullable=False, default=8)
    brood_frames_avg = db.Column(db.Numeric(4, 1), nullable=False, default=6.5)
    varroa_mite_pct = db.Column(db.Numeric(4, 2), nullable=False, default=1.2)
    floral_forage_source = db.Column(db.String(100), nullable=False, default="Mustard & Sunflower")
    health_status = db.Column(db.String(30), nullable=False, default="strong", index=True)

    farm = db.relationship("Farm", foreign_keys=[farm_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "colony_code": self.colony_code,
            "species": self.species,
            "box_count": self.box_count,
            "queen_age_months": self.queen_age_months,
            "brood_frames_avg": float(self.brood_frames_avg),
            "varroa_mite_pct": float(self.varroa_mite_pct),
            "floral_forage_source": self.floral_forage_source,
            "health_status": self.health_status,
        }


class PollinationContract(TimestampMixin, db.Model):
    """Orchard/crop pollination hive placement contract with yield-boost KPI."""

    __tablename__ = "pollination_contracts"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    colony_id = db.Column(BIGINT_PK, db.ForeignKey("apiary_colonies.id", ondelete="CASCADE"), nullable=False, index=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="SET NULL"), nullable=True)
    contract_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    target_crop = db.Column(db.String(60), nullable=False)
    hives_deployed = db.Column(db.Integer, nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    rental_fee_inr = db.Column(db.Numeric(10, 2), nullable=False)
    estimated_yield_boost_pct = db.Column(db.Numeric(5, 2), nullable=False, default=18.0)
    status = db.Column(db.String(30), nullable=False, default="active")

    colony = db.relationship("ApiaryColony", foreign_keys=[colony_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "colony_id": self.colony_id,
            "colony_code": self.colony.colony_code if self.colony else None,
            "farm_id": self.farm_id,
            "plot_id": self.plot_id,
            "contract_code": self.contract_code,
            "target_crop": self.target_crop,
            "hives_deployed": self.hives_deployed,
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "end_date": self.end_date.isoformat() if self.end_date else None,
            "rental_fee_inr": float(self.rental_fee_inr),
            "estimated_yield_boost_pct": float(self.estimated_yield_boost_pct),
            "status": self.status,
        }


class HoneyHarvestLot(TimestampMixin, db.Model):
    """Raw & NMR-tested honey extraction batch with moisture & HMF quality grading."""

    __tablename__ = "honey_harvest_lots"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    colony_id = db.Column(BIGINT_PK, db.ForeignKey("apiary_colonies.id", ondelete="CASCADE"), nullable=False, index=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    harvested_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    lot_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    harvest_date = db.Column(db.Date, nullable=False)
    floral_origin = db.Column(db.String(80), nullable=False)
    quantity_kg = db.Column(db.Numeric(9, 2), nullable=False)
    moisture_pct = db.Column(db.Numeric(4, 2), nullable=False)
    hmf_mg_kg = db.Column(db.Numeric(6, 2), nullable=False, default=12.0)
    nmr_authentic = db.Column(db.Boolean, nullable=False, default=True)
    agmark_grade = db.Column(db.String(30), nullable=False)
    valuation_inr = db.Column(db.Numeric(12, 2), nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "colony_id": self.colony_id,
            "farm_id": self.farm_id,
            "lot_code": self.lot_code,
            "harvest_date": self.harvest_date.isoformat() if self.harvest_date else None,
            "floral_origin": self.floral_origin,
            "quantity_kg": float(self.quantity_kg),
            "moisture_pct": float(self.moisture_pct),
            "hmf_mg_kg": float(self.hmf_mg_kg),
            "nmr_authentic": self.nmr_authentic,
            "agmark_grade": self.agmark_grade,
            "valuation_inr": float(self.valuation_inr),
        }
