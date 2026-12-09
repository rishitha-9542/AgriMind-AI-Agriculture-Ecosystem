"""Phase 8 Dairy, Livestock & Integrated Mixed-Farming ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class LivestockHerd(TimestampMixin, db.Model):
    """Registered livestock herd or dairy unit linked to a farm."""

    __tablename__ = "livestock_herds"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    managed_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    herd_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    species = db.Column(db.String(40), nullable=False, index=True)  # cattle, buffalo, goat, poultry
    breed = db.Column(db.String(80), nullable=False)
    head_count = db.Column(db.Integer, nullable=False)
    lactating_count = db.Column(db.Integer, nullable=False, default=0)
    avg_body_weight_kg = db.Column(db.Numeric(7, 2), nullable=False, default=420.0)
    housing_system = db.Column(db.String(40), nullable=False, default="loose_barn")
    status = db.Column(db.String(30), nullable=False, default="active", index=True)

    farm = db.relationship("Farm", foreign_keys=[farm_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "herd_code": self.herd_code,
            "species": self.species,
            "breed": self.breed,
            "head_count": self.head_count,
            "lactating_count": self.lactating_count,
            "avg_body_weight_kg": float(self.avg_body_weight_kg),
            "housing_system": self.housing_system,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class MilkYieldLog(TimestampMixin, db.Model):
    """Daily milk collection, fat/SNF quality grading & revenue log."""

    __tablename__ = "milk_yield_logs"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    herd_id = db.Column(BIGINT_PK, db.ForeignKey("livestock_herds.id", ondelete="CASCADE"), nullable=False, index=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    recorded_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    log_date = db.Column(db.Date, nullable=False, index=True)
    shift = db.Column(db.String(20), nullable=False, default="combined")
    liters_produced = db.Column(db.Numeric(9, 2), nullable=False)
    fat_pct = db.Column(db.Numeric(4, 2), nullable=False, default=4.2)
    snf_pct = db.Column(db.Numeric(4, 2), nullable=False, default=8.5)
    rate_per_liter_inr = db.Column(db.Numeric(8, 2), nullable=False, default=44.0)
    gross_revenue_inr = db.Column(db.Numeric(12, 2), nullable=False)
    manure_compost_kg = db.Column(db.Numeric(9, 2), nullable=False, default=0.0)

    herd = db.relationship("LivestockHerd", foreign_keys=[herd_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "herd_id": self.herd_id,
            "herd_code": self.herd.herd_code if self.herd else None,
            "farm_id": self.farm_id,
            "log_date": self.log_date.isoformat() if self.log_date else None,
            "shift": self.shift,
            "liters_produced": float(self.liters_produced),
            "fat_pct": float(self.fat_pct),
            "snf_pct": float(self.snf_pct),
            "rate_per_liter_inr": float(self.rate_per_liter_inr),
            "gross_revenue_inr": float(self.gross_revenue_inr),
            "manure_compost_kg": float(self.manure_compost_kg),
        }


class VeterinaryHealthEvent(TimestampMixin, db.Model):
    """Vaccination, deworming, mastitis check, and treatment compliance event."""

    __tablename__ = "veterinary_health_events"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    herd_id = db.Column(BIGINT_PK, db.ForeignKey("livestock_herds.id", ondelete="CASCADE"), nullable=False, index=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    recorded_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    event_type = db.Column(db.String(40), nullable=False, index=True)  # vaccination, deworming, treatment, inspection
    protocol_name = db.Column(db.String(120), nullable=False)
    event_date = db.Column(db.Date, nullable=False, index=True)
    next_due_date = db.Column(db.Date, nullable=True, index=True)
    animals_treated = db.Column(db.Integer, nullable=False)
    withdrawal_days = db.Column(db.Integer, nullable=False, default=0)
    cost_inr = db.Column(db.Numeric(10, 2), nullable=False, default=0.0)
    notes = db.Column(db.Text, nullable=True)

    herd = db.relationship("LivestockHerd", foreign_keys=[herd_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "herd_id": self.herd_id,
            "herd_code": self.herd.herd_code if self.herd else None,
            "farm_id": self.farm_id,
            "event_type": self.event_type,
            "protocol_name": self.protocol_name,
            "event_date": self.event_date.isoformat() if self.event_date else None,
            "next_due_date": self.next_due_date.isoformat() if self.next_due_date else None,
            "animals_treated": self.animals_treated,
            "withdrawal_days": self.withdrawal_days,
            "cost_inr": float(self.cost_inr),
            "notes": self.notes,
        }


class FeedRationPlan(TimestampMixin, db.Model):
    """Balanced Dry Matter, Crude Protein & TDN ration plan per herd."""

    __tablename__ = "feed_ration_plans"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    herd_id = db.Column(BIGINT_PK, db.ForeignKey("livestock_herds.id", ondelete="CASCADE"), nullable=False, index=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    green_fodder_kg_head = db.Column(db.Numeric(6, 2), nullable=False)
    dry_fodder_kg_head = db.Column(db.Numeric(6, 2), nullable=False)
    concentrate_kg_head = db.Column(db.Numeric(6, 2), nullable=False)
    mineral_mix_g_head = db.Column(db.Numeric(6, 2), nullable=False, default=50.0)
    dry_matter_intake_kg = db.Column(db.Numeric(7, 2), nullable=False)
    crude_protein_g = db.Column(db.Numeric(8, 2), nullable=False)
    daily_herd_feed_cost_inr = db.Column(db.Numeric(10, 2), nullable=False)
    ration_status = db.Column(db.String(30), nullable=False, default="balanced")

    herd = db.relationship("LivestockHerd", foreign_keys=[herd_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "herd_id": self.herd_id,
            "herd_code": self.herd.herd_code if self.herd else None,
            "farm_id": self.farm_id,
            "green_fodder_kg_head": float(self.green_fodder_kg_head),
            "dry_fodder_kg_head": float(self.dry_fodder_kg_head),
            "concentrate_kg_head": float(self.concentrate_kg_head),
            "mineral_mix_g_head": float(self.mineral_mix_g_head),
            "dry_matter_intake_kg": float(self.dry_matter_intake_kg),
            "crude_protein_g": float(self.crude_protein_g),
            "daily_herd_feed_cost_inr": float(self.daily_herd_feed_cost_inr),
            "ration_status": self.ration_status,
        }
