"""Phase 9 Biosecurity, Pesticide MRL Testing & Export Phytosanitary ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class PreHarvestIntervalRule(TimestampMixin, db.Model):
    """Crop-chemical Pre-Harvest Interval (PHI) and MRL regulatory reference rule."""

    __tablename__ = "pre_harvest_interval_rules"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="CASCADE"), nullable=False, index=True)
    recorded_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    crop_name = db.Column(db.String(60), nullable=False)
    active_ingredient = db.Column(db.String(100), nullable=False, index=True)
    spray_date = db.Column(db.Date, nullable=False, index=True)
    phi_days = db.Column(db.Integer, nullable=False)
    safe_harvest_date = db.Column(db.Date, nullable=False, index=True)
    codex_mrl_ppm = db.Column(db.Numeric(8, 4), nullable=False)
    eu_mrl_ppm = db.Column(db.Numeric(8, 4), nullable=False)
    lock_status = db.Column(db.String(30), nullable=False, default="locked", index=True)

    plot = db.relationship("FarmPlot", foreign_keys=[plot_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "plot_id": self.plot_id,
            "plot_name": self.plot.name if self.plot else None,
            "crop_name": self.crop_name,
            "active_ingredient": self.active_ingredient,
            "spray_date": self.spray_date.isoformat() if self.spray_date else None,
            "phi_days": self.phi_days,
            "safe_harvest_date": self.safe_harvest_date.isoformat() if self.safe_harvest_date else None,
            "codex_mrl_ppm": float(self.codex_mrl_ppm),
            "eu_mrl_ppm": float(self.eu_mrl_ppm),
            "lock_status": self.lock_status,
        }


class PesticideMrlTest(TimestampMixin, db.Model):
    """GC-MS / LC-MS laboratory pesticide residue assay against export MRL thresholds."""

    __tablename__ = "pesticide_mrl_tests"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="CASCADE"), nullable=False, index=True)
    submitted_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    sample_code = db.Column(db.String(50), unique=True, nullable=False, index=True)
    laboratory_name = db.Column(db.String(140), nullable=False)
    target_market = db.Column(db.String(40), nullable=False, default="EU_EFSA")
    analytes_json = db.Column(db.JSON, nullable=False, default=list)
    max_ratio_to_limit = db.Column(db.Numeric(7, 4), nullable=False, default=0.0)
    compliance_result = db.Column(db.String(30), nullable=False, index=True)
    tested_at = db.Column(db.Date, nullable=False)

    plot = db.relationship("FarmPlot", foreign_keys=[plot_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "plot_id": self.plot_id,
            "plot_name": self.plot.name if self.plot else None,
            "sample_code": self.sample_code,
            "laboratory_name": self.laboratory_name,
            "target_market": self.target_market,
            "analytes": self.analytes_json or [],
            "max_ratio_to_limit": float(self.max_ratio_to_limit),
            "compliance_result": self.compliance_result,
            "tested_at": self.tested_at.isoformat() if self.tested_at else None,
        }


class PhytosanitaryCertificate(TimestampMixin, db.Model):
    """Tamper-evident export phytosanitary dossier linked to passing MRL tests."""

    __tablename__ = "phytosanitary_certificates"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    mrl_test_id = db.Column(BIGINT_PK, db.ForeignKey("pesticide_mrl_tests.id", ondelete="RESTRICT"), nullable=False, index=True)
    issued_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    certificate_no = db.Column(db.String(50), unique=True, nullable=False, index=True)
    commodity = db.Column(db.String(80), nullable=False)
    consignment_tonnes = db.Column(db.Numeric(10, 2), nullable=False)
    importing_country = db.Column(db.String(80), nullable=False)
    quarantine_pest_free = db.Column(db.Boolean, nullable=False, default=True)
    dossier_sha256 = db.Column(db.String(64), nullable=False)
    status = db.Column(db.String(30), nullable=False, default="issued", index=True)

    mrl_test = db.relationship("PesticideMrlTest", foreign_keys=[mrl_test_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "mrl_test_id": self.mrl_test_id,
            "sample_code": self.mrl_test.sample_code if self.mrl_test else None,
            "certificate_no": self.certificate_no,
            "commodity": self.commodity,
            "consignment_tonnes": float(self.consignment_tonnes),
            "importing_country": self.importing_country,
            "quarantine_pest_free": self.quarantine_pest_free,
            "dossier_sha256": self.dossier_sha256,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class ExportLotInspection(TimestampMixin, db.Model):
    """Port-of-exit visual, moisture & packaging biosecurity inspection checklist."""

    __tablename__ = "export_lot_inspections"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    certificate_id = db.Column(BIGINT_PK, db.ForeignKey("phytosanitary_certificates.id", ondelete="CASCADE"), nullable=False, index=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    inspector_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    container_seal_no = db.Column(db.String(50), nullable=False)
    moisture_pct = db.Column(db.Numeric(5, 2), nullable=False)
    foreign_matter_pct = db.Column(db.Numeric(5, 2), nullable=False, default=0.0)
    ispm15_wood_compliant = db.Column(db.Boolean, nullable=False, default=True)
    verdict = db.Column(db.String(30), nullable=False, default="cleared")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "certificate_id": self.certificate_id,
            "farm_id": self.farm_id,
            "container_seal_no": self.container_seal_no,
            "moisture_pct": float(self.moisture_pct),
            "foreign_matter_pct": float(self.foreign_matter_pct),
            "ispm15_wood_compliant": self.ispm15_wood_compliant,
            "verdict": self.verdict,
        }
