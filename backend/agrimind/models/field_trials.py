"""Phase 9 Agronomic Field Trials & RCBD Statistical Validation ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class AgronomicTrialProtocol(TimestampMixin, db.Model):
    """On-farm replicated variety / input comparison trial protocol."""

    __tablename__ = "agronomic_trial_protocols"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    lead_agronomist_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    trial_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    title = db.Column(db.String(160), nullable=False)
    crop_name = db.Column(db.String(60), nullable=False)
    design_type = db.Column(db.String(30), nullable=False, default="RCBD")
    metric_unit = db.Column(db.String(30), nullable=False, default="kg_per_ha")
    status = db.Column(db.String(30), nullable=False, default="active")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "trial_code": self.trial_code,
            "title": self.title,
            "crop_name": self.crop_name,
            "design_type": self.design_type,
            "metric_unit": self.metric_unit,
            "status": self.status,
        }


class TrialObservationMetric(TimestampMixin, db.Model):
    """Individual treatment x block replication measurement."""

    __tablename__ = "trial_observation_metrics"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    trial_id = db.Column(BIGINT_PK, db.ForeignKey("agronomic_trial_protocols.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="SET NULL"), nullable=True)
    treatment_name = db.Column(db.String(80), nullable=False)
    block_code = db.Column(db.String(30), nullable=False)
    yield_value = db.Column(db.Numeric(10, 3), nullable=False)
    lodging_pct = db.Column(db.Numeric(5, 2), nullable=False, default=0.0)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "trial_id": self.trial_id,
            "plot_id": self.plot_id,
            "treatment": self.treatment_name,
            "block": self.block_code,
            "yield_value": float(self.yield_value),
            "lodging_pct": float(self.lodging_pct),
        }


class TrialStatisticalSummary(TimestampMixin, db.Model):
    """Persisted ANOVA, F-stat, LSD & CV% report for an agronomic trial."""

    __tablename__ = "trial_statistical_summaries"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    trial_id = db.Column(BIGINT_PK, db.ForeignKey("agronomic_trial_protocols.id", ondelete="CASCADE"), nullable=False, index=True)
    grand_mean = db.Column(db.Numeric(10, 3), nullable=False)
    f_statistic = db.Column(db.Numeric(8, 3), nullable=False)
    lsd_05 = db.Column(db.Numeric(8, 3), nullable=False)
    cv_pct = db.Column(db.Numeric(6, 2), nullable=False)
    winning_treatment = db.Column(db.String(80), nullable=False)
    rankings_json = db.Column(db.JSON, nullable=False, default=list)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "trial_id": self.trial_id,
            "grand_mean": float(self.grand_mean),
            "f_statistic": float(self.f_statistic),
            "lsd_05": float(self.lsd_05),
            "cv_pct": float(self.cv_pct),
            "winning_treatment": self.winning_treatment,
            "treatment_rankings": self.rankings_json or [],
        }
