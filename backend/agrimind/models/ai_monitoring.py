"""Phase 7A AI Model Production Health Snapshots & Version Monitoring ORM model."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin, utcnow


class MLModelHealthSnapshot(TimestampMixin, db.Model):
    """Point-in-time production confidence, traffic volume, and artifact integrity snapshot."""

    __tablename__ = "ml_model_health_snapshots"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    ml_model_id = db.Column(BIGINT_PK, db.ForeignKey("ml_models.id", ondelete="CASCADE"), nullable=False, index=True)
    captured_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    task_type = db.Column(db.String(50), nullable=False, index=True)
    model_version = db.Column(db.String(40), nullable=False)
    predictions_total = db.Column(db.Integer, nullable=False, default=0)
    avg_confidence = db.Column(db.Numeric(5, 4), nullable=False, default=0.0)
    low_confidence_count = db.Column(db.Integer, nullable=False, default=0)
    low_confidence_rate_pct = db.Column(db.Numeric(5, 2), nullable=False, default=0.0)
    health_status = db.Column(db.String(30), nullable=False, default="healthy", index=True)
    artifact_verified = db.Column(db.Boolean, nullable=False, default=True)
    snapshot_meta_json = db.Column(db.JSON, nullable=False, default=dict)
    captured_at = db.Column(db.DateTime, default=utcnow, nullable=False, index=True)

    ml_model = db.relationship("MLModel", foreign_keys=[ml_model_id])
    captured_by = db.relationship("User", foreign_keys=[captured_by_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "ml_model_id": self.ml_model_id,
            "captured_by_id": self.captured_by_id,
            "task_type": self.task_type,
            "model_version": self.model_version,
            "predictions_total": self.predictions_total,
            "avg_confidence": float(self.avg_confidence),
            "low_confidence_count": self.low_confidence_count,
            "low_confidence_rate_pct": float(self.low_confidence_rate_pct),
            "health_status": self.health_status,
            "artifact_verified": self.artifact_verified,
            "snapshot_meta": self.snapshot_meta_json or {},
            "captured_at": self.captured_at.isoformat() if self.captured_at else None,
        }


class CropYieldForecast(TimestampMixin, db.Model):
    """Multi-factor P10/P50/P90 crop yield forecast persisted for a farm plot."""

    __tablename__ = "crop_yield_forecasts"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    crop_name = db.Column(db.String(80), nullable=False, index=True)
    area_acres = db.Column(db.Numeric(10, 2), nullable=False)
    p10_kg_per_acre = db.Column(db.Numeric(10, 2), nullable=False)
    p50_kg_per_acre = db.Column(db.Numeric(10, 2), nullable=False)
    p90_kg_per_acre = db.Column(db.Numeric(10, 2), nullable=False)
    p50_total_kg = db.Column(db.Numeric(12, 2), nullable=False)
    estimated_revenue_inr_p50 = db.Column(db.Numeric(14, 2), nullable=False)
    uncertainty_band_pct = db.Column(db.Numeric(5, 2), nullable=False)
    factors_json = db.Column(db.JSON, nullable=False, default=dict)

    farm = db.relationship("Farm", foreign_keys=[farm_id])
    plot = db.relationship("FarmPlot", foreign_keys=[plot_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "plot_id": self.plot_id,
            "plot_name": self.plot.name if self.plot else None,
            "crop_name": self.crop_name,
            "area_acres": float(self.area_acres),
            "p10_kg_per_acre": float(self.p10_kg_per_acre),
            "p50_kg_per_acre": float(self.p50_kg_per_acre),
            "p90_kg_per_acre": float(self.p90_kg_per_acre),
            "p50_total_kg": float(self.p50_total_kg),
            "estimated_revenue_inr_p50": float(self.estimated_revenue_inr_p50),
            "uncertainty_band_pct": float(self.uncertainty_band_pct),
            "factors": self.factors_json or {},
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class AiRecommendationFeedback(TimestampMixin, db.Model):
    """Real-world farmer/agronomist feedback closing the AI prediction accuracy loop."""

    __tablename__ = "ai_recommendation_feedbacks"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    user_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    recommendation_id = db.Column(
        BIGINT_PK, db.ForeignKey("crop_recommendations.id", ondelete="CASCADE"), nullable=True, index=True
    )
    detection_id = db.Column(
        BIGINT_PK, db.ForeignKey("disease_detections.id", ondelete="CASCADE"), nullable=True, index=True
    )
    feedback_target = db.Column(db.String(40), nullable=False, index=True)
    rating_1_to_5 = db.Column(db.SmallInteger, nullable=False)
    adoption_status = db.Column(db.String(30), nullable=False, default="adopted", index=True)
    actual_crop_grown = db.Column(db.String(80), nullable=True)
    actual_yield_kg_acre = db.Column(db.Numeric(10, 2), nullable=True)
    outcome_notes = db.Column(db.String(400), nullable=True)

    user = db.relationship("User", foreign_keys=[user_id])
    recommendation = db.relationship("CropRecommendation", foreign_keys=[recommendation_id])
    detection = db.relationship("DiseaseDetection", foreign_keys=[detection_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "recommendation_id": self.recommendation_id,
            "detection_id": self.detection_id,
            "feedback_target": self.feedback_target,
            "rating_1_to_5": self.rating_1_to_5,
            "adoption_status": self.adoption_status,
            "actual_crop_grown": self.actual_crop_grown,
            "actual_yield_kg_acre": float(self.actual_yield_kg_acre) if self.actual_yield_kg_acre is not None else None,
            "outcome_notes": self.outcome_notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class AgronomicAnomalyFlag(TimestampMixin, db.Model):
    """Automated outlier/anomaly flag across farm soil, irrigation, or disease series."""

    __tablename__ = "agronomic_anomaly_flags"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="SET NULL"), nullable=True, index=True)
    detected_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    domain = db.Column(db.String(40), nullable=False, index=True)
    metric_name = db.Column(db.String(80), nullable=False, index=True)
    observed_value = db.Column(db.Numeric(12, 2), nullable=False)
    baseline_mean = db.Column(db.Numeric(12, 2), nullable=False)
    z_score = db.Column(db.Numeric(6, 2), nullable=False)
    severity = db.Column(db.String(20), nullable=False, default="watch", index=True)
    status = db.Column(db.String(20), nullable=False, default="open", index=True)
    summary = db.Column(db.String(300), nullable=False)

    farm = db.relationship("Farm", foreign_keys=[farm_id])
    plot = db.relationship("FarmPlot", foreign_keys=[plot_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "plot_id": self.plot_id,
            "plot_name": self.plot.name if self.plot else None,
            "domain": self.domain,
            "metric_name": self.metric_name,
            "observed_value": float(self.observed_value),
            "baseline_mean": float(self.baseline_mean),
            "z_score": float(self.z_score),
            "severity": self.severity,
            "status": self.status,
            "summary": self.summary,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class ModelDriftReport(TimestampMixin, db.Model):
    """Production PSI & prediction confidence drift evaluation report per ML model."""

    __tablename__ = "model_drift_reports"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    ml_model_id = db.Column(BIGINT_PK, db.ForeignKey("ml_models.id", ondelete="CASCADE"), nullable=False, index=True)
    evaluated_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    task_type = db.Column(db.String(50), nullable=False, index=True)
    sample_size = db.Column(db.Integer, nullable=False, default=0)
    overall_psi = db.Column(db.Numeric(6, 4), nullable=False, default=0.0)
    avg_confidence = db.Column(db.Numeric(5, 4), nullable=False, default=0.0)
    drift_status = db.Column(db.String(30), nullable=False, default="stable", index=True)
    retraining_recommended = db.Column(db.Boolean, nullable=False, default=False)
    report_details_json = db.Column(db.JSON, nullable=False, default=dict)

    ml_model = db.relationship("MLModel", foreign_keys=[ml_model_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "ml_model_id": self.ml_model_id,
            "model_version": self.ml_model.version if self.ml_model else None,
            "task_type": self.task_type,
            "sample_size": self.sample_size,
            "overall_psi": float(self.overall_psi),
            "avg_confidence": float(self.avg_confidence),
            "drift_status": self.drift_status,
            "retraining_recommended": self.retraining_recommended,
            "report_details": self.report_details_json or {},
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
