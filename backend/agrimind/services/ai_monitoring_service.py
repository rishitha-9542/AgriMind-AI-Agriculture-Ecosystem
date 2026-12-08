"""Phase 7A AI Model Production Health Monitoring & Version Rollback Service."""

from pathlib import Path

from agrimind.common.constants import AI_TASK_TYPES
from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.ai_monitoring import MLModelHealthSnapshot, ModelDriftReport
from agrimind.models.ai_records import CropRecommendation, DiseaseDetection, MLModel
from agrimind.models.base import utcnow
from agrimind.repositories.ai_repository import AIModelRepository
from agrimind.services.ai_registry_service import AIModelRegistryService
from agrimind.services.audit_service import AuditService
from ml.inference.drift_detector import evaluate_model_drift


class AiMonitoringService:
    """Computes live inference traffic health, confidence degradation alerts, and version rollbacks."""

    @staticmethod
    def capture_health_snapshot(actor, model_id: int) -> dict:
        model_obj = AIModelRepository.get_by_id(model_id)
        if not model_obj:
            raise ApiError("Registered AI model not found.", status_code=404, code="MODEL_NOT_FOUND")

        if model_obj.task_type == "crop_recommendation":
            records = CropRecommendation.query.filter(
                (CropRecommendation.ml_model_id == model_obj.id)
                | (CropRecommendation.model_version == model_obj.version)
            ).all()
        else:
            records = DiseaseDetection.query.filter(
                (DiseaseDetection.ml_model_id == model_obj.id)
                | (DiseaseDetection.model_version == model_obj.version)
            ).all()

        total = len(records)
        confs = [float(r.confidence_score) for r in records]
        avg_conf = round(sum(confs) / total, 4) if total else 0.0
        low_cnt = sum(1 for c in confs if c < 0.65)
        low_rate = round((low_cnt / total) * 100.0, 2) if total else 0.0
        artifact_ok = Path(model_obj.artifact_path).is_file()

        if not artifact_ok or (total >= 3 and low_rate > 25.0):
            health = "degraded"
        elif total == 0:
            health = "no_traffic"
        else:
            health = "healthy"

        snap = MLModelHealthSnapshot(
            ml_model_id=model_obj.id,
            captured_by_id=actor.id,
            task_type=model_obj.task_type,
            model_version=model_obj.version,
            predictions_total=total,
            avg_confidence=avg_conf,
            low_confidence_count=low_cnt,
            low_confidence_rate_pct=low_rate,
            health_status=health,
            artifact_verified=artifact_ok,
            snapshot_meta_json={"is_active": model_obj.is_active, "algorithm": model_obj.algorithm},
            captured_at=utcnow(),
        )
        db.session.add(snap)
        db.session.flush()
        AuditService.log(
            action="ai.model_health_snapshot",
            entity_type="ml_model_health_snapshot",
            entity_id=snap.id,
            actor=actor,
            details={"ml_model_id": model_obj.id, "health_status": health, "predictions_total": total},
        )
        db.session.commit()
        return snap.to_dict()

    @staticmethod
    def get_monitoring_overview() -> dict:
        snapshots = MLModelHealthSnapshot.query.order_by(MLModelHealthSnapshot.id.desc()).limit(30).all()
        rollback_candidates = {}
        for task_type in AI_TASK_TYPES:
            standby = (
                MLModel.query.filter_by(task_type=task_type, is_active=False)
                .order_by(MLModel.id.desc())
                .all()
            )
            valid = [m.to_dict(artifact_exists=True) for m in standby if Path(m.artifact_path).is_file()]
            rollback_candidates[task_type] = valid

        return {
            "snapshots": [s.to_dict() for s in snapshots],
            "rollback_candidates": rollback_candidates,
        }

    @staticmethod
    def rollback_to_standby(actor, task_type: str) -> dict:
        if task_type not in AI_TASK_TYPES:
            raise ApiError(f"Unsupported task_type '{task_type}'.", status_code=400, code="INVALID_AI_TASK")
        candidates = (
            MLModel.query.filter_by(task_type=task_type, is_active=False)
            .order_by(MLModel.id.desc())
            .all()
        )
        target = next((m for m in candidates if Path(m.artifact_path).is_file()), None)
        if not target:
            raise ApiError(
                f"No valid standby version on disk available to roll back '{task_type}'.",
                status_code=404,
                code="ROLLBACK_UNAVAILABLE",
            )
        activated = AIModelRegistryService.activate_model(actor, target.id)
        AuditService.log(
            action="ai.model_rollback",
            entity_type="ml_model",
            entity_id=target.id,
            actor=actor,
            details={"task_type": task_type, "rolled_back_to_version": target.version},
        )
        db.session.commit()
        return activated

    @staticmethod
    def evaluate_drift(actor, model_id: int) -> dict:
        model_obj = AIModelRepository.get_by_id(model_id)
        if not model_obj:
            raise ApiError("Registered AI model not found.", status_code=404, code="MODEL_NOT_FOUND")

        if model_obj.task_type == "crop_recommendation":
            records = (
                CropRecommendation.query.filter(
                    (CropRecommendation.ml_model_id == model_obj.id)
                    | (CropRecommendation.model_version == model_obj.version)
                )
                .order_by(CropRecommendation.created_at.desc())
                .limit(200)
                .all()
            )
            crop_samples = [
                {
                    "nitrogen": float(r.nitrogen),
                    "phosphorus": float(r.phosphorus),
                    "potassium": float(r.potassium),
                    "ph": float(r.ph),
                    "temperature_c": float(r.temperature_c),
                    "humidity_pct": float(r.humidity_pct),
                    "rainfall_mm": float(r.rainfall_mm),
                }
                for r in records
            ]
        else:
            records = (
                DiseaseDetection.query.filter(
                    (DiseaseDetection.ml_model_id == model_obj.id)
                    | (DiseaseDetection.model_version == model_obj.version)
                )
                .order_by(DiseaseDetection.created_at.desc())
                .limit(200)
                .all()
            )
            crop_samples = None

        confs = [float(r.confidence_score) for r in records]
        drift = evaluate_model_drift(model_obj.task_type, crop_samples=crop_samples, confidences=confs)

        report = ModelDriftReport(
            ml_model_id=model_obj.id,
            evaluated_by_id=actor.id,
            task_type=model_obj.task_type,
            sample_size=drift["sample_size"],
            overall_psi=drift["overall_psi"],
            avg_confidence=drift["avg_confidence"],
            drift_status=drift["drift_status"],
            retraining_recommended=drift["retraining_recommended"],
            report_details_json={"feature_psi": drift["feature_psi"], "model_version": model_obj.version},
        )
        db.session.add(report)
        db.session.flush()
        AuditService.log(
            action="ai.model_drift_evaluated",
            entity_type="model_drift_report",
            entity_id=report.id,
            actor=actor,
            details={"ml_model_id": model_obj.id, "drift_status": drift["drift_status"], "overall_psi": drift["overall_psi"]},
        )
        db.session.commit()
        return report.to_dict()

    @staticmethod
    def list_drift_reports() -> list[dict]:
        rows = ModelDriftReport.query.order_by(ModelDriftReport.created_at.desc(), ModelDriftReport.id.desc()).limit(25).all()
        return [r.to_dict() for r in rows]
