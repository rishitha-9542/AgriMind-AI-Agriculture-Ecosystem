"""Local AI model registry, readiness verification, and version activation service."""

import json
from datetime import datetime
from pathlib import Path

from flask import current_app

from agrimind.common.constants import AI_TASK_TYPES
from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.ai_records import MLModel
from agrimind.models.base import utcnow
from agrimind.models.user import User
from agrimind.repositories.ai_repository import AIModelRepository
from agrimind.services.audit_service import AuditService


class AIModelRegistryService:
    @staticmethod
    def _models_root() -> Path:
        return Path(current_app.config["ML_MODELS_DIR"]).resolve()

    @staticmethod
    def _resolve_artifact_path(manifest_dir: Path, raw_artifact: str) -> Path:
        candidate = Path(raw_artifact)
        if candidate.is_absolute():
            return candidate
        return (manifest_dir / candidate).resolve()

    @classmethod
    def _read_manifest_file(cls, manifest_path: Path) -> dict | None:
        try:
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception:
            return None
        required = ("task_type", "version", "algorithm", "artifact_file")
        if not all(key in data and data[key] for key in required):
            return None
        if data["task_type"] not in AI_TASK_TYPES:
            return None
        artifact = cls._resolve_artifact_path(manifest_path.parent, data["artifact_file"])
        if not artifact.is_file():
            return None
        return {
            **data,
            "resolved_artifact_path": str(artifact),
            "resolved_manifest_path": str(manifest_path.resolve()),
        }

    @classmethod
    def get_active_model_with_disk_check(cls, task_type: str) -> tuple[MLModel | None, bool]:
        if task_type not in AI_TASK_TYPES:
            raise ApiError("Invalid AI task type.", status_code=400, code="INVALID_AI_TASK")

        active = AIModelRepository.get_active_for_task(task_type)
        if active and Path(active.artifact_path).is_file():
            return active, True

        # Fallback: check local manifest directly (root or versioned subdir) if DB hasn't been synced yet
        task_dir = cls._models_root() / task_type
        manifest_path = task_dir / "manifest.json"
        if not manifest_path.is_file() and task_dir.exists():
            candidates = sorted(task_dir.rglob("manifest.json"))
            if candidates:
                manifest_path = candidates[-1]
        if manifest_path.is_file():
            parsed = cls._read_manifest_file(manifest_path)
            if parsed:
                return None, True

        return active, False

    @classmethod
    def get_status(cls) -> dict:
        result = {}
        for task_type in AI_TASK_TYPES:
            active, disk_ready = cls.get_active_model_with_disk_check(task_type)
            if active and disk_ready:
                result[task_type] = {
                    "ready": True,
                    "status": "ready",
                    "active_model": active.to_dict(artifact_exists=True),
                    "message": f"Trained model {active.version} ({active.algorithm}) is loaded and ready.",
                }
            elif disk_ready:
                task_dir = cls._models_root() / task_type
                parsed = cls._read_manifest_file(task_dir / "manifest.json")
                result[task_type] = {
                    "ready": True,
                    "status": "ready_unsynced",
                    "active_model": {
                        "version": parsed["version"],
                        "algorithm": parsed["algorithm"],
                        "dataset_name": parsed.get("dataset_name"),
                        "metrics": parsed.get("metrics", {}),
                        "artifact_path": parsed["resolved_artifact_path"],
                    },
                    "message": f"Local trained artifact {parsed['version']} found on disk.",
                }
            else:
                result[task_type] = {
                    "ready": False,
                    "status": "not_trained",
                    "active_model": active.to_dict(artifact_exists=False) if active else None,
                    "message": (
                        f"No trained local model artifact found for '{task_type}'. "
                        "Place a dataset under ml/datasets/raw/ and run the local training script."
                    ),
                }
        return result

    @classmethod
    def list_models(cls, task_type: str | None = None) -> list[dict]:
        if task_type and task_type not in AI_TASK_TYPES:
            raise ApiError("Invalid AI task type.", status_code=400, code="INVALID_AI_TASK")
        models = AIModelRepository.list_all(task_type=task_type)
        return [m.to_dict(artifact_exists=Path(m.artifact_path).is_file()) for m in models]

    @classmethod
    def sync_local_models(cls, actor: User) -> dict:
        root = cls._models_root()
        registered = []
        skipped = []

        for task_type in AI_TASK_TYPES:
            task_dir = root / task_type
            if not task_dir.exists():
                continue

            manifests = sorted(task_dir.rglob("manifest.json"))
            for manifest_path in manifests:
                parsed = cls._read_manifest_file(manifest_path)
                if not parsed:
                    skipped.append(str(manifest_path))
                    continue

                trained_at = None
                if parsed.get("trained_at"):
                    try:
                        trained_at = datetime.fromisoformat(parsed["trained_at"].replace("Z", "+00:00")).replace(
                            tzinfo=None
                        )
                    except ValueError:
                        trained_at = utcnow()

                existing = AIModelRepository.get_by_task_and_version(parsed["task_type"], parsed["version"])
                if existing:
                    existing.algorithm = parsed["algorithm"]
                    existing.dataset_name = parsed.get("dataset_name")
                    existing.artifact_path = parsed["resolved_artifact_path"]
                    existing.metadata_path = parsed.get("metadata_file")
                    existing.metrics_json = parsed.get("metrics", {})
                    existing.trained_at = trained_at or existing.trained_at
                    model_obj = existing
                else:
                    has_active = AIModelRepository.get_active_for_task(parsed["task_type"]) is not None
                    model_obj = MLModel(
                        task_type=parsed["task_type"],
                        version=parsed["version"],
                        algorithm=parsed["algorithm"],
                        dataset_name=parsed.get("dataset_name"),
                        artifact_path=parsed["resolved_artifact_path"],
                        metadata_path=parsed.get("metadata_file"),
                        metrics_json=parsed.get("metrics", {}),
                        is_active=not has_active,
                        trained_at=trained_at or utcnow(),
                        created_by_id=actor.id,
                    )
                    db.session.add(model_obj)
                    db.session.flush()

                registered.append(model_obj.to_dict(artifact_exists=True))

        AuditService.log(
            action="ai.models_sync",
            entity_type="ml_model",
            actor=actor,
            details={"registered_count": len(registered), "skipped_count": len(skipped)},
        )
        db.session.commit()
        return {"registered": registered, "skipped": skipped}

    @classmethod
    def activate_model(cls, actor: User, model_id: int) -> dict:
        model_obj = AIModelRepository.get_by_id(model_id)
        if not model_obj:
            raise ApiError("Registered AI model not found.", status_code=404, code="MODEL_NOT_FOUND")
        if not Path(model_obj.artifact_path).is_file():
            raise ApiError(
                "Cannot activate model because its artifact file is missing from local disk.",
                status_code=400,
                code="MODEL_ARTIFACT_MISSING",
            )

        AIModelRepository.deactivate_all_for_task(model_obj.task_type)
        model_obj.is_active = True

        AuditService.log(
            action="ai.model_activate",
            entity_type="ml_model",
            entity_id=model_obj.id,
            actor=actor,
            details={"task_type": model_obj.task_type, "version": model_obj.version},
        )
        db.session.commit()
        return model_obj.to_dict(artifact_exists=True)
