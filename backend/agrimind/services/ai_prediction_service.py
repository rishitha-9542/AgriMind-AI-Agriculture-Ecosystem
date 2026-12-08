"""Service layer for AI Crop Recommendation, Plant Disease Detection, and Prediction History."""

import sys
from pathlib import Path

from flask import current_app

from agrimind.common.errors import ApiError
from agrimind.common.pagination import paginate_query
from agrimind.common.security import save_leaf_image
from agrimind.extensions import db
from agrimind.models.ai_records import CropRecommendation, DiseaseDetection
from agrimind.models.user import User
from agrimind.repositories.ai_repository import CropRecommendationRepository, DiseaseDetectionRepository
from agrimind.repositories.farm_repository import FarmRepository, PlotRepository
from agrimind.services.ai_registry_service import AIModelRegistryService
from agrimind.services.audit_service import AuditService
from agrimind.services.farm_service import FarmService

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.inference.crop_predictor import explain_crop_inputs, predict_crop_suitability  # noqa: E402
from ml.inference.disease_predictor import compute_confidence_calibration, detect_leaf_disease  # noqa: E402
from ml.inference.exceptions import InvalidImageError, ModelNotTrainedError  # noqa: E402


class AIPredictionService:
    @staticmethod
    def _resolve_farm_and_plot(user: User, farm_id: int | None, plot_id: int | None) -> tuple[int | None, int | None]:
        resolved_farm_id = farm_id
        resolved_plot_id = plot_id

        if plot_id is not None:
            plot = PlotRepository.get_by_id(plot_id)
            if not plot:
                raise ApiError("Selected plot not found.", status_code=404, code="PLOT_NOT_FOUND")
            FarmService._ensure_farm_read_access(user, plot.farm)
            if resolved_farm_id is not None and plot.farm_id != resolved_farm_id:
                raise ApiError("Selected plot does not belong to the selected farm.", status_code=400, code="PLOT_FARM_MISMATCH")
            resolved_farm_id = plot.farm_id
        elif farm_id is not None:
            farm = FarmRepository.get_by_id(farm_id)
            if not farm:
                raise ApiError("Selected farm not found.", status_code=404, code="FARM_NOT_FOUND")
            FarmService._ensure_farm_read_access(user, farm)

        return resolved_farm_id, resolved_plot_id

    @classmethod
    def recommend_crop(cls, user: User, data: dict) -> dict:
        farm_id, plot_id = cls._resolve_farm_and_plot(user, data.get("farm_id"), data.get("plot_id"))
        active_model, disk_ready = AIModelRegistryService.get_active_model_with_disk_check("crop_recommendation")
        if not disk_ready:
            raise ApiError(
                "No trained crop recommendation model is available. Please train a local model before requesting predictions.",
                status_code=503,
                code="MODEL_NOT_TRAINED",
            )

        explicit_artifact = active_model.artifact_path if active_model else None
        try:
            prediction = predict_crop_suitability(
                models_dir=current_app.config["ML_MODELS_DIR"],
                nitrogen=data["nitrogen"],
                phosphorus=data["phosphorus"],
                potassium=data["potassium"],
                ph=data["ph"],
                temperature_c=data["temperature_c"],
                humidity_pct=data["humidity_pct"],
                rainfall_mm=data["rainfall_mm"],
                explicit_artifact_path=explicit_artifact,
            )
        except ModelNotTrainedError as exc:
            raise ApiError(str(exc), status_code=503, code="MODEL_NOT_TRAINED") from exc

        soil_analysis_payload = dict(prediction["soil_analysis"] or {})
        if prediction.get("explanation"):
            soil_analysis_payload["explanation"] = prediction["explanation"]

        record = CropRecommendation(
            user_id=user.id,
            farm_id=farm_id,
            plot_id=plot_id,
            ml_model_id=active_model.id if active_model else None,
            nitrogen=data["nitrogen"],
            phosphorus=data["phosphorus"],
            potassium=data["potassium"],
            ph=data["ph"],
            temperature_c=data["temperature_c"],
            humidity_pct=data["humidity_pct"],
            rainfall_mm=data["rainfall_mm"],
            recommended_crop=prediction["recommended_crop"],
            confidence_score=prediction["confidence_score"],
            top_candidates_json=prediction["top_candidates"],
            soil_analysis_json=soil_analysis_payload,
            model_version=prediction["model_version"],
        )
        CropRecommendationRepository.create(record)
        db.session.flush()

        AuditService.log(
            action="ai.crop_recommend",
            entity_type="crop_recommendation",
            entity_id=record.id,
            actor=user,
            details={
                "recommended_crop": record.recommended_crop,
                "confidence": float(record.confidence_score),
                "model_version": record.model_version,
            },
        )
        db.session.commit()
        payload = record.to_dict()
        payload["explanation"] = soil_analysis_payload.get("explanation")
        return payload

    @classmethod
    def explain_crop_recommendation(cls, user: User, recommendation_id: int) -> dict:
        record = db.session.get(CropRecommendation, recommendation_id)
        if not record:
            raise ApiError("Crop recommendation record not found.", status_code=404, code="NOT_FOUND")
        if user.role != "admin" and record.user_id != user.id:
            if record.farm_id is None:
                raise ApiError("Access denied to this recommendation.", status_code=403, code="FORBIDDEN_PERMISSION")
            farm = FarmRepository.get_by_id(record.farm_id)
            if not farm:
                raise ApiError("Access denied to this recommendation.", status_code=403, code="FORBIDDEN_PERMISSION")
            FarmService._ensure_farm_read_access(user, farm)

        soil_analysis = record.soil_analysis_json or {}
        explanation = soil_analysis.get("explanation")
        if not explanation:
            explanation = explain_crop_inputs(
                feature_values={
                    "nitrogen": float(record.nitrogen),
                    "phosphorus": float(record.phosphorus),
                    "potassium": float(record.potassium),
                    "temperature_c": float(record.temperature_c),
                    "humidity_pct": float(record.humidity_pct),
                    "ph": float(record.ph),
                    "rainfall_mm": float(record.rainfall_mm),
                },
                soil_analysis=soil_analysis,
                candidates=record.top_candidates_json or [],
            )
        return {
            "recommendation_id": record.id,
            "recommended_crop": record.recommended_crop,
            "confidence_score": float(record.confidence_score),
            "model_version": record.model_version,
            "explanation": explanation,
        }

    @classmethod
    def list_crop_recommendations(
        cls,
        user: User,
        page: int,
        per_page: int,
        farm_id: int | None = None,
        plot_id: int | None = None,
    ) -> dict:
        if farm_id is not None or plot_id is not None:
            cls._resolve_farm_and_plot(user, farm_id, plot_id)

        scoped_user_id = None if user.role == "admin" else user.id
        query = CropRecommendationRepository.list_query(user_id=scoped_user_id, farm_id=farm_id, plot_id=plot_id)
        return paginate_query(query, lambda item: item.to_dict(), page, per_page)

    @classmethod
    def detect_disease(cls, user: User, file_storage, farm_id: int | None = None, plot_id: int | None = None) -> dict:
        resolved_farm_id, resolved_plot_id = cls._resolve_farm_and_plot(user, farm_id, plot_id)
        active_model, disk_ready = AIModelRegistryService.get_active_model_with_disk_check("disease_detection")
        if not disk_ready:
            raise ApiError(
                "No trained crop disease detection model is available. Please train a local CNN model before scanning leaf images.",
                status_code=503,
                code="MODEL_NOT_TRAINED",
            )

        filename, dest_path = save_leaf_image(file_storage)
        explicit_artifact = active_model.artifact_path if active_model else None
        try:
            prediction = detect_leaf_disease(
                models_dir=current_app.config["ML_MODELS_DIR"],
                image_path=dest_path,
                explicit_artifact_path=explicit_artifact,
            )
        except ModelNotTrainedError as exc:
            dest_path.unlink(missing_ok=True)
            raise ApiError(str(exc), status_code=503, code="MODEL_NOT_TRAINED") from exc
        except InvalidImageError as exc:
            dest_path.unlink(missing_ok=True)
            raise ApiError(str(exc), status_code=400, code="INVALID_LEAF_IMAGE") from exc

        advice_payload = dict(prediction["treatment_advice"] or {})
        if prediction.get("confidence_report"):
            advice_payload["confidence_report"] = prediction["confidence_report"]

        record = DiseaseDetection(
            user_id=user.id,
            farm_id=resolved_farm_id,
            plot_id=resolved_plot_id,
            ml_model_id=active_model.id if active_model else None,
            image_path=filename,
            image_quality_json=prediction["image_quality"],
            crop_name=prediction["crop_name"],
            predicted_disease=prediction["predicted_disease"],
            confidence_score=prediction["confidence_score"],
            top_predictions_json=prediction["top_predictions"],
            severity_level=prediction["severity_level"],
            affected_area_pct=prediction["affected_area_pct"],
            treatment_advice_json=advice_payload,
            model_version=prediction["model_version"],
        )
        DiseaseDetectionRepository.create(record)
        db.session.flush()

        AuditService.log(
            action="ai.disease_detect",
            entity_type="disease_detection",
            entity_id=record.id,
            actor=user,
            details={
                "predicted_disease": record.predicted_disease,
                "severity_level": record.severity_level,
                "confidence": float(record.confidence_score),
                "model_version": record.model_version,
            },
        )
        db.session.commit()
        payload = record.to_dict()
        payload["confidence_report"] = advice_payload.get("confidence_report")
        return payload

    @classmethod
    def get_disease_confidence_report(cls, user: User, detection_id: int) -> dict:
        record = db.session.get(DiseaseDetection, detection_id)
        if not record:
            raise ApiError("Disease detection record not found.", status_code=404, code="NOT_FOUND")
        if user.role != "admin" and record.user_id != user.id:
            if record.farm_id is None:
                raise ApiError("Access denied to this detection record.", status_code=403, code="FORBIDDEN_PERMISSION")
            farm = FarmRepository.get_by_id(record.farm_id)
            if not farm:
                raise ApiError("Access denied to this detection record.", status_code=403, code="FORBIDDEN_PERMISSION")
            FarmService._ensure_farm_read_access(user, farm)

        advice = record.treatment_advice_json or {}
        report = advice.get("confidence_report")
        if not report:
            tops = record.top_predictions_json or []
            probs = [float(c.get("confidence", 0.0)) for c in tops] or [float(record.confidence_score)]
            report = compute_confidence_calibration(
                probs, tops, image_quality=record.image_quality_json or {}
            )
        return {
            "detection_id": record.id,
            "predicted_disease": record.predicted_disease,
            "severity_level": record.severity_level,
            "confidence_score": float(record.confidence_score),
            "model_version": record.model_version,
            "confidence_report": report,
        }

    @classmethod
    def list_disease_detections(
        cls,
        user: User,
        page: int,
        per_page: int,
        farm_id: int | None = None,
        plot_id: int | None = None,
        severity: str | None = None,
    ) -> dict:
        if farm_id is not None or plot_id is not None:
            cls._resolve_farm_and_plot(user, farm_id, plot_id)

        scoped_user_id = None if user.role == "admin" else user.id
        query = DiseaseDetectionRepository.list_query(
            user_id=scoped_user_id, farm_id=farm_id, plot_id=plot_id, severity=severity
        )
        return paginate_query(query, lambda item: item.to_dict(), page, per_page)
