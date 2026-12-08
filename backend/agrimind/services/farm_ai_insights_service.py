"""Phase 7A Unified Farm AI Agronomy & Risk Briefing Service."""

from __future__ import annotations

from sqlalchemy import func

from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.ai_monitoring import (
    AgronomicAnomalyFlag,
    CropYieldForecast,
)
from agrimind.models.ai_records import CropRecommendation
from agrimind.models.disease_intelligence import DiseaseOutbreakAlert
from agrimind.models.farm import Farm, FarmPlot
from agrimind.services.ai_feedback_service import AiFeedbackService
from agrimind.services.farm_service import FarmService
from agrimind.services.soil_analysis_service import SoilAnalysisService


class FarmAiInsightsService:
    """Synthesizes cross-module Phase 7A AI signals into one actionable farm briefing."""

    @staticmethod
    def get_farm_briefing(user, farm_id: int) -> dict:
        farm = db.session.get(Farm, farm_id)
        if farm is None:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_read_access(user, farm)

        plots = FarmPlot.query.filter_by(farm_id=farm.id).order_by(FarmPlot.id.asc()).all()

        recent_recs = (
            CropRecommendation.query.filter_by(farm_id=farm.id)
            .order_by(CropRecommendation.created_at.desc(), CropRecommendation.id.desc())
            .limit(5)
            .all()
        )
        recent_forecasts = (
            CropYieldForecast.query.filter_by(farm_id=farm.id)
            .order_by(CropYieldForecast.created_at.desc(), CropYieldForecast.id.desc())
            .limit(5)
            .all()
        )
        open_anomalies = (
            AgronomicAnomalyFlag.query.filter_by(farm_id=farm.id, status="open")
            .order_by(AgronomicAnomalyFlag.created_at.desc())
            .limit(10)
            .all()
        )
        active_outbreaks = (
            DiseaseOutbreakAlert.query.filter(
                DiseaseOutbreakAlert.status == "active",
                (DiseaseOutbreakAlert.farm_id == farm.id)
                | (func.lower(DiseaseOutbreakAlert.district) == (farm.district or "").lower()),
            )
            .order_by(DiseaseOutbreakAlert.epidemic_risk_score.desc())
            .limit(5)
            .all()
        )

        soil_warnings: list[str] = []
        lowest_trajectory: float | None = None
        for plot in plots:
            intel = SoilAnalysisService.get_plot_trend_intelligence(user, plot.id)
            if intel.get("sample_count", 0) >= 2:
                score = float(intel["trajectory_score"])
                if lowest_trajectory is None or score < lowest_trajectory:
                    lowest_trajectory = score
                for w in intel.get("early_warnings", []):
                    soil_warnings.append(f"{plot.name}: {w}")

        feedback_summary = AiFeedbackService.accuracy_summary(user)

        priorities: list[str] = []
        if open_anomalies:
            priorities.append(f"Inspect {len(open_anomalies)} open agronomic anomaly flag(s) across soil/water/lesions.")
        if active_outbreaks:
            top = active_outbreaks[0]
            priorities.append(
                f"Active district outbreak: {top.disease_name} on {top.crop_name} (risk {top.epidemic_risk_score}/100)."
            )
        if soil_warnings:
            priorities.extend(soil_warnings[:3])
        if not priorities:
            priorities.append("All monitored farm AI indicators look stable; continue scheduled scouting and soil tests.")

        if any(a.severity == "critical" for a in open_anomalies) or len(active_outbreaks) >= 2:
            readiness_tier = "action_required"
        elif open_anomalies or active_outbreaks or soil_warnings:
            readiness_tier = "monitor"
        else:
            readiness_tier = "optimal"

        return {
            "farm_id": farm.id,
            "farm_name": farm.name,
            "readiness_tier": readiness_tier,
            "lowest_soil_trajectory_score": lowest_trajectory,
            "soil_warnings": soil_warnings,
            "open_anomaly_count": len(open_anomalies),
            "open_anomalies": [a.to_dict() for a in open_anomalies],
            "active_outbreak_count": len(active_outbreaks),
            "active_outbreaks": [o.to_dict() for o in active_outbreaks],
            "latest_forecasts": [f.to_dict() for f in recent_forecasts],
            "latest_recommendations": [r.to_dict() for r in recent_recs],
            "feedback_summary": feedback_summary,
            "priority_actions": priorities,
        }
