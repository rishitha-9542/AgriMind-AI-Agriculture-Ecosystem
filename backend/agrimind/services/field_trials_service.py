"""Phase 9 Agronomic Field Trials & RCBD ANOVA Service."""

from __future__ import annotations

import uuid

from ml.inference.trial_anova_engine import compute_rcbd_anova

from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.field_trials import (
    AgronomicTrialProtocol,
    TrialObservationMetric,
    TrialStatisticalSummary,
)
from agrimind.models.user import User
from agrimind.repositories.farm_repository import FarmRepository
from agrimind.services.farm_service import FarmService
from agrimind.services.iot_service import IotService


class FieldTrialsService:
    @staticmethod
    def create_trial(user: User, payload: dict) -> dict:
        farm = FarmRepository.get_by_id(payload["farm_id"])
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)
        trial = AgronomicTrialProtocol(
            farm_id=farm.id,
            lead_agronomist_id=user.id,
            trial_code=f"TRL-{uuid.uuid4().hex[:6].upper()}",
            title=payload["title"].strip(),
            crop_name=payload["crop_name"].strip(),
            design_type=payload.get("design_type", "RCBD"),
            metric_unit=payload.get("metric_unit", "kg_per_ha"),
        )
        db.session.add(trial)
        db.session.commit()
        return trial.to_dict()

    @staticmethod
    def list_trials(user: User) -> list[dict]:
        query = AgronomicTrialProtocol.query.order_by(AgronomicTrialProtocol.id.desc())
        farm_ids = IotService._accessible_farm_ids(user)
        if farm_ids is not None:
            if not farm_ids:
                return []
            query = query.filter(AgronomicTrialProtocol.farm_id.in_(farm_ids))
        return [t.to_dict() for t in query.all()]

    @staticmethod
    def add_observations(user: User, trial_id: int, observations: list[dict]) -> list[dict]:
        trial = db.session.get(AgronomicTrialProtocol, trial_id)
        if not trial:
            raise ApiError("Trial protocol not found.", status_code=404, code="TRIAL_NOT_FOUND")
        farm = FarmRepository.get_by_id(trial.farm_id)
        FarmService._ensure_farm_write_access(user, farm)

        created = []
        for obs in observations:
            rec = TrialObservationMetric(
                trial_id=trial.id,
                plot_id=obs.get("plot_id"),
                treatment_name=str(obs["treatment"]).strip(),
                block_code=str(obs["block"]).strip(),
                yield_value=float(obs["yield_value"]),
                lodging_pct=float(obs.get("lodging_pct", 0.0)),
            )
            db.session.add(rec)
            created.append(rec)
        db.session.commit()
        return [c.to_dict() for c in created]

    @staticmethod
    def run_anova(user: User, trial_id: int) -> dict:
        trial = db.session.get(AgronomicTrialProtocol, trial_id)
        if not trial:
            raise ApiError("Trial protocol not found.", status_code=404, code="TRIAL_NOT_FOUND")
        farm = FarmRepository.get_by_id(trial.farm_id)
        FarmService._ensure_farm_read_access(user, farm)

        obs = TrialObservationMetric.query.filter_by(trial_id=trial.id).all()
        if len(obs) < 4:
            raise ApiError("At least 4 trial observations are required before running ANOVA.", status_code=400, code="INSUFFICIENT_OBSERVATIONS")

        res = compute_rcbd_anova([o.to_dict() for o in obs])
        summary = TrialStatisticalSummary(
            trial_id=trial.id,
            grand_mean=res["grand_mean"],
            f_statistic=res["f_statistic"],
            lsd_05=res["lsd_05"],
            cv_pct=res["cv_pct"],
            winning_treatment=res["winning_treatment"],
            rankings_json=res["treatment_rankings"],
        )
        db.session.add(summary)
        trial.status = "analyzed"
        db.session.commit()
        return res
