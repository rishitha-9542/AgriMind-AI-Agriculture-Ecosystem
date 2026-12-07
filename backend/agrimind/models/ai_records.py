"""ORM models for local AI model registry, crop recommendations, and disease detections."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin, utcnow


class MLModel(TimestampMixin, db.Model):
    """Registered local ML model artifact and evaluation metrics."""

    __tablename__ = "ml_models"
    __table_args__ = (
        db.UniqueConstraint("task_type", "version", name="uq_ml_models_task_version"),
    )

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    task_type = db.Column(db.String(50), nullable=False, index=True)
    version = db.Column(db.String(40), nullable=False)
    algorithm = db.Column(db.String(100), nullable=False)
    dataset_name = db.Column(db.String(150), nullable=True)
    artifact_path = db.Column(db.String(500), nullable=False)
    metadata_path = db.Column(db.String(500), nullable=True)
    metrics_json = db.Column(db.JSON, nullable=False, default=dict)
    is_active = db.Column(db.Boolean, nullable=False, default=False, index=True)
    trained_at = db.Column(db.DateTime, nullable=True)
    created_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    created_by = db.relationship("User", foreign_keys=[created_by_id])

    def to_dict(self, artifact_exists: bool | None = None) -> dict:
        data = {
            "id": self.id,
            "task_type": self.task_type,
            "version": self.version,
            "algorithm": self.algorithm,
            "dataset_name": self.dataset_name,
            "artifact_path": self.artifact_path,
            "metadata_path": self.metadata_path,
            "metrics": self.metrics_json or {},
            "is_active": self.is_active,
            "trained_at": self.trained_at.isoformat() if self.trained_at else None,
            "created_by_id": self.created_by_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if artifact_exists is not None:
            data["artifact_exists"] = artifact_exists
        return data


class CropRecommendation(db.Model):
    """Persisted crop recommendation prediction and soil/environmental analysis."""

    __tablename__ = "crop_recommendations"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    user_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="SET NULL"), nullable=True, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="SET NULL"), nullable=True, index=True)
    ml_model_id = db.Column(BIGINT_PK, db.ForeignKey("ml_models.id", ondelete="SET NULL"), nullable=True)

    nitrogen = db.Column(db.Numeric(7, 2), nullable=False)
    phosphorus = db.Column(db.Numeric(7, 2), nullable=False)
    potassium = db.Column(db.Numeric(7, 2), nullable=False)
    ph = db.Column(db.Numeric(4, 2), nullable=False)
    temperature_c = db.Column(db.Numeric(5, 2), nullable=False)
    humidity_pct = db.Column(db.Numeric(5, 2), nullable=False)
    rainfall_mm = db.Column(db.Numeric(7, 2), nullable=False)

    recommended_crop = db.Column(db.String(100), nullable=False, index=True)
    confidence_score = db.Column(db.Numeric(5, 4), nullable=False)
    top_candidates_json = db.Column(db.JSON, nullable=False, default=list)
    soil_analysis_json = db.Column(db.JSON, nullable=False, default=dict)
    model_version = db.Column(db.String(40), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)

    user = db.relationship("User", foreign_keys=[user_id])
    farm = db.relationship("Farm", foreign_keys=[farm_id])
    plot = db.relationship("FarmPlot", foreign_keys=[plot_id])
    ml_model = db.relationship("MLModel", foreign_keys=[ml_model_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "plot_id": self.plot_id,
            "plot_name": self.plot.name if self.plot else None,
            "ml_model_id": self.ml_model_id,
            "model_version": self.model_version,
            "inputs": {
                "nitrogen": float(self.nitrogen),
                "phosphorus": float(self.phosphorus),
                "potassium": float(self.potassium),
                "ph": float(self.ph),
                "temperature_c": float(self.temperature_c),
                "humidity_pct": float(self.humidity_pct),
                "rainfall_mm": float(self.rainfall_mm),
            },
            "recommended_crop": self.recommended_crop,
            "confidence_score": float(self.confidence_score),
            "top_candidates": self.top_candidates_json or [],
            "soil_analysis": self.soil_analysis_json or {},
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class DiseaseDetection(db.Model):
    """Persisted plant leaf disease detection, severity assessment, and advice."""

    __tablename__ = "disease_detections"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    user_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="SET NULL"), nullable=True, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="SET NULL"), nullable=True, index=True)
    ml_model_id = db.Column(BIGINT_PK, db.ForeignKey("ml_models.id", ondelete="SET NULL"), nullable=True)

    image_path = db.Column(db.String(500), nullable=False)
    image_quality_json = db.Column(db.JSON, nullable=False, default=dict)
    crop_name = db.Column(db.String(100), nullable=True)
    predicted_disease = db.Column(db.String(150), nullable=False, index=True)
    confidence_score = db.Column(db.Numeric(5, 4), nullable=False)
    top_predictions_json = db.Column(db.JSON, nullable=False, default=list)
    severity_level = db.Column(db.String(30), nullable=False, index=True)
    affected_area_pct = db.Column(db.Numeric(5, 2), nullable=False, default=0)
    treatment_advice_json = db.Column(db.JSON, nullable=False, default=dict)
    model_version = db.Column(db.String(40), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)

    user = db.relationship("User", foreign_keys=[user_id])
    farm = db.relationship("Farm", foreign_keys=[farm_id])
    plot = db.relationship("FarmPlot", foreign_keys=[plot_id])
    ml_model = db.relationship("MLModel", foreign_keys=[ml_model_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "plot_id": self.plot_id,
            "plot_name": self.plot.name if self.plot else None,
            "ml_model_id": self.ml_model_id,
            "model_version": self.model_version,
            "image_url": f"/api/v1/ai/disease-detections/image/{self.image_path}",
            "image_quality": self.image_quality_json or {},
            "crop_name": self.crop_name,
            "predicted_disease": self.predicted_disease,
            "confidence_score": float(self.confidence_score),
            "top_predictions": self.top_predictions_json or [],
            "severity_level": self.severity_level,
            "affected_area_pct": float(self.affected_area_pct),
            "treatment_advice": self.treatment_advice_json or {},
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
