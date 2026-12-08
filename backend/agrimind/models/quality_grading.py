"""Phase 6 Post-Harvest Grain Quality Assay Grading & Milling Batch ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class GrainQualityAssay(TimestampMixin, db.Model):
    """Lab quality inspection, moisture/aflatoxin grading, and SHA-256 certificate for a lot."""

    __tablename__ = "grain_quality_assays"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    lot_id = db.Column(
        BIGINT_PK, db.ForeignKey("warehouse_storage_lots.id", ondelete="SET NULL"), nullable=True, index=True
    )
    inspector_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    assay_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    crop_name = db.Column(db.String(80), nullable=False, index=True)
    standard_body = db.Column(db.String(40), nullable=False, default="AGMARK")
    moisture_pct = db.Column(db.Numeric(5, 2), nullable=False)
    foreign_matter_pct = db.Column(db.Numeric(5, 2), nullable=False, default=0.5)
    broken_grains_pct = db.Column(db.Numeric(5, 2), nullable=False, default=1.5)
    weevil_damage_pct = db.Column(db.Numeric(5, 2), nullable=False, default=0.0)
    protein_pct = db.Column(db.Numeric(5, 2), nullable=True)
    aflatoxin_ppb = db.Column(db.Numeric(6, 2), nullable=False, default=2.0)
    computed_grade = db.Column(db.String(40), nullable=False, index=True)
    quality_index_score = db.Column(db.Numeric(5, 2), nullable=False)
    passed_certification = db.Column(db.Boolean, nullable=False, default=True, index=True)
    certificate_hash = db.Column(db.String(64), nullable=False)
    notes = db.Column(db.String(400), nullable=True)

    farm = db.relationship("Farm", foreign_keys=[farm_id])
    lot = db.relationship("WarehouseStorageLot", foreign_keys=[lot_id])
    inspector = db.relationship("User", foreign_keys=[inspector_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "lot_id": self.lot_id,
            "lot_batch_code": self.lot.batch_code if self.lot else None,
            "inspector_id": self.inspector_id,
            "assay_code": self.assay_code,
            "crop_name": self.crop_name,
            "standard_body": self.standard_body,
            "moisture_pct": float(self.moisture_pct),
            "foreign_matter_pct": float(self.foreign_matter_pct),
            "broken_grains_pct": float(self.broken_grains_pct),
            "weevil_damage_pct": float(self.weevil_damage_pct),
            "protein_pct": float(self.protein_pct) if self.protein_pct is not None else None,
            "aflatoxin_ppb": float(self.aflatoxin_ppb),
            "computed_grade": self.computed_grade,
            "quality_index_score": float(self.quality_index_score),
            "passed_certification": self.passed_certification,
            "certificate_hash": self.certificate_hash,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class ProcessingBatchRun(TimestampMixin, db.Model):
    """Post-harvest cleaning, grading, milling, and recovery mass-balance ledger."""

    __tablename__ = "processing_batch_runs"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    lot_id = db.Column(
        BIGINT_PK, db.ForeignKey("warehouse_storage_lots.id", ondelete="SET NULL"), nullable=True, index=True
    )
    assay_id = db.Column(
        BIGINT_PK, db.ForeignKey("grain_quality_assays.id", ondelete="SET NULL"), nullable=True, index=True
    )
    created_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    run_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    facility_name = db.Column(db.String(140), nullable=False)
    process_type = db.Column(db.String(40), nullable=False, index=True)
    input_weight_kg = db.Column(db.Numeric(12, 2), nullable=False)
    output_primary_kg = db.Column(db.Numeric(12, 2), nullable=False)
    byproduct_bran_husk_kg = db.Column(db.Numeric(12, 2), nullable=False, default=0.0)
    reject_loss_kg = db.Column(db.Numeric(12, 2), nullable=False, default=0.0)
    recovery_yield_pct = db.Column(db.Numeric(5, 2), nullable=False)
    processing_cost_inr = db.Column(db.Numeric(12, 2), nullable=False, default=0.0)
    processed_date = db.Column(db.Date, nullable=False, index=True)
    notes = db.Column(db.String(400), nullable=True)

    farm = db.relationship("Farm", foreign_keys=[farm_id])
    lot = db.relationship("WarehouseStorageLot", foreign_keys=[lot_id])
    assay = db.relationship("GrainQualityAssay", foreign_keys=[assay_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "lot_id": self.lot_id,
            "assay_id": self.assay_id,
            "run_code": self.run_code,
            "facility_name": self.facility_name,
            "process_type": self.process_type,
            "input_weight_kg": float(self.input_weight_kg),
            "output_primary_kg": float(self.output_primary_kg),
            "byproduct_bran_husk_kg": float(self.byproduct_bran_husk_kg),
            "reject_loss_kg": float(self.reject_loss_kg),
            "recovery_yield_pct": float(self.recovery_yield_pct),
            "processing_cost_inr": float(self.processing_cost_inr),
            "processed_date": self.processed_date.isoformat() if self.processed_date else None,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
