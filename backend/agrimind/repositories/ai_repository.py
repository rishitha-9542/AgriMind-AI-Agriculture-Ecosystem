"""Repository layer for MLModel, CropRecommendation, and DiseaseDetection."""

from agrimind.extensions import db
from agrimind.models.ai_records import CropRecommendation, DiseaseDetection, MLModel


class AIModelRepository:
    @staticmethod
    def get_by_id(model_id: int) -> MLModel | None:
        return db.session.get(MLModel, model_id)

    @staticmethod
    def get_by_task_and_version(task_type: str, version: str) -> MLModel | None:
        return MLModel.query.filter_by(task_type=task_type, version=version).first()

    @staticmethod
    def get_active_for_task(task_type: str) -> MLModel | None:
        return MLModel.query.filter_by(task_type=task_type, is_active=True).first()

    @staticmethod
    def list_all(task_type: str | None = None) -> list[MLModel]:
        query = MLModel.query
        if task_type:
            query = query.filter_by(task_type=task_type)
        return query.order_by(MLModel.task_type.asc(), MLModel.created_at.desc(), MLModel.id.desc()).all()

    @staticmethod
    def deactivate_all_for_task(task_type: str) -> None:
        MLModel.query.filter_by(task_type=task_type, is_active=True).update({"is_active": False}, synchronize_session=False)


class CropRecommendationRepository:
    @staticmethod
    def create(record: CropRecommendation) -> CropRecommendation:
        db.session.add(record)
        return record

    @staticmethod
    def get_by_id(rec_id: int) -> CropRecommendation | None:
        return db.session.get(CropRecommendation, rec_id)

    @staticmethod
    def list_query(user_id: int | None = None, farm_id: int | None = None, plot_id: int | None = None):
        query = CropRecommendation.query
        if user_id is not None:
            query = query.filter(CropRecommendation.user_id == user_id)
        if farm_id is not None:
            query = query.filter(CropRecommendation.farm_id == farm_id)
        if plot_id is not None:
            query = query.filter(CropRecommendation.plot_id == plot_id)
        return query.order_by(CropRecommendation.created_at.desc(), CropRecommendation.id.desc())


class DiseaseDetectionRepository:
    @staticmethod
    def create(record: DiseaseDetection) -> DiseaseDetection:
        db.session.add(record)
        return record

    @staticmethod
    def get_by_id(detection_id: int) -> DiseaseDetection | None:
        return db.session.get(DiseaseDetection, detection_id)

    @staticmethod
    def list_query(user_id: int | None = None, farm_id: int | None = None, plot_id: int | None = None, severity: str | None = None):
        query = DiseaseDetection.query
        if user_id is not None:
            query = query.filter(DiseaseDetection.user_id == user_id)
        if farm_id is not None:
            query = query.filter(DiseaseDetection.farm_id == farm_id)
        if plot_id is not None:
            query = query.filter(DiseaseDetection.plot_id == plot_id)
        if severity:
            query = query.filter(DiseaseDetection.severity_level == severity)
        return query.order_by(DiseaseDetection.created_at.desc(), DiseaseDetection.id.desc())
