"""Phase 6 Regenerative Agriculture Practices & Carbon Credit Ledger ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class CarbonPracticeLog(TimestampMixin, db.Model):
    """Verified regenerative field practice contributing soil carbon & GHG abatement."""

    __tablename__ = "carbon_practice_logs"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="SET NULL"), nullable=True, index=True)
    recorded_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    verified_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    practice_type = db.Column(db.String(40), nullable=False, index=True)
    start_date = db.Column(db.Date, nullable=False, index=True)
    duration_months = db.Column(db.Integer, nullable=False, default=12)
    area_acres = db.Column(db.Numeric(10, 2), nullable=False)
    baseline_soc_pct = db.Column(db.Numeric(5, 2), nullable=True)
    projected_soc_delta_pct = db.Column(db.Numeric(6, 4), nullable=False)
    gross_co2e_tonnes = db.Column(db.Numeric(10, 4), nullable=False)
    net_verified_tonnes = db.Column(db.Numeric(10, 4), nullable=False)
    estimated_value_inr = db.Column(db.Numeric(12, 2), nullable=False)
    verification_status = db.Column(db.String(30), nullable=False, default="logged", index=True)
    evidence_notes = db.Column(db.Text, nullable=True)
    calculation_meta_json = db.Column(db.JSON, nullable=False, default=dict)

    farm = db.relationship("Farm", foreign_keys=[farm_id])
    plot = db.relationship("FarmPlot", foreign_keys=[plot_id])
    recorded_by = db.relationship("User", foreign_keys=[recorded_by_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "plot_id": self.plot_id,
            "plot_name": self.plot.name if self.plot else None,
            "practice_type": self.practice_type,
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "duration_months": self.duration_months,
            "area_acres": float(self.area_acres),
            "baseline_soc_pct": float(self.baseline_soc_pct) if self.baseline_soc_pct is not None else None,
            "projected_soc_delta_pct": float(self.projected_soc_delta_pct),
            "gross_co2e_tonnes": float(self.gross_co2e_tonnes),
            "net_verified_tonnes": float(self.net_verified_tonnes),
            "estimated_value_inr": float(self.estimated_value_inr),
            "verification_status": self.verification_status,
            "evidence_notes": self.evidence_notes,
            "calculation_meta": self.calculation_meta_json or {},
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class CarbonCreditBatch(TimestampMixin, db.Model):
    """Minted carbon credit batch with risk buffer holdback & SHA-256 certificate verification."""

    __tablename__ = "carbon_credit_batches"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    issued_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    serial_number = db.Column(db.String(60), unique=True, nullable=False, index=True)
    registry_standard = db.Column(db.String(60), nullable=False, default="Verra-VM0042")
    vintage_year = db.Column(db.Integer, nullable=False, index=True)
    gross_tonnes = db.Column(db.Numeric(10, 4), nullable=False)
    buffer_pool_tonnes = db.Column(db.Numeric(10, 4), nullable=False)
    net_credits_tco2e = db.Column(db.Numeric(10, 4), nullable=False)
    unit_price_inr = db.Column(db.Numeric(10, 2), nullable=False, default=1450.0)
    status = db.Column(db.String(30), nullable=False, default="minted", index=True)
    buyer_entity = db.Column(db.String(160), nullable=True)
    certificate_hash = db.Column(db.String(64), nullable=False)
    retired_at = db.Column(db.DateTime, nullable=True)
    source_log_ids_json = db.Column(db.JSON, nullable=False, default=list)

    farm = db.relationship("Farm", foreign_keys=[farm_id])
    issued_by = db.relationship("User", foreign_keys=[issued_by_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "serial_number": self.serial_number,
            "registry_standard": self.registry_standard,
            "vintage_year": self.vintage_year,
            "gross_tonnes": float(self.gross_tonnes),
            "buffer_pool_tonnes": float(self.buffer_pool_tonnes),
            "net_credits_tco2e": float(self.net_credits_tco2e),
            "unit_price_inr": float(self.unit_price_inr),
            "total_valuation_inr": round(float(self.net_credits_tco2e) * float(self.unit_price_inr), 2),
            "status": self.status,
            "buyer_entity": self.buyer_entity,
            "certificate_hash": self.certificate_hash,
            "retired_at": self.retired_at.isoformat() if self.retired_at else None,
            "source_log_ids": self.source_log_ids_json or [],
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
