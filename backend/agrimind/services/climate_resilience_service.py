"""Phase 6 Seasonal Climate Vulnerability Scoring & Contingency Playbooks Service."""

from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.base import utcnow
from agrimind.models.climate_resilience import ClimateContingencyPlan, ClimateRiskAssessment
from agrimind.models.farm import FarmPlot
from agrimind.models.irrigation import WaterConsumptionLog, WaterSourceBudget
from agrimind.models.user import User
from agrimind.models.weather import WeatherObservation
from agrimind.repositories.farm_repository import FarmRepository
from agrimind.services.audit_service import AuditService
from agrimind.services.farm_service import FarmService
from agrimind.services.iot_service import IotService

DEFAULT_CLIMATE_PLAYBOOKS = [
    {
        "hazard_type": "drought",
        "title": "Micro-Irrigation Deficit & Soil Mulch Protocol",
        "trigger_condition": "14-day net water balance below -30 mm or root moisture < 25%",
        "action_checklist": [
            "Switch schedules to critical-stage alternate-row drip irrigation",
            "Apply 5 cm straw/organic residue mulch to slash soil evaporation",
            "Prioritize short-duration drought-tolerant cultivars on fallow plots",
        ],
        "estimated_cost": 4500.0,
    },
    {
        "hazard_type": "flood",
        "title": "Monsoon Excess Runoff & Root-Zone Drainage Playbook",
        "trigger_condition": "48-hour forecast rainfall >= 65 mm",
        "action_checklist": [
            "De-silt peripheral storm drains and open furrow outlets",
            "Suspend nitrogen fertilization until standing water recedes",
            "Inspect stem collar rot susceptibility after 72 hours",
        ],
        "estimated_cost": 3200.0,
    },
    {
        "hazard_type": "heatwave",
        "title": "Canopy Cooling & Evapotranspiration Buffer Plan",
        "trigger_condition": "Maximum ambient temperature >= 39C for 2+ consecutive days",
        "action_checklist": [
            "Run pre-dawn/dusk light micro-sprinkler cooling cycles",
            "Foliar potassium silicate spray during evening window",
            "Schedule harvest of heat-sensitive perishables before 9:00 AM",
        ],
        "estimated_cost": 2800.0,
    },
    {
        "hazard_type": "frost",
        "title": "Overnight Radiation Frost Shield",
        "trigger_condition": "Minimum night temperature <= 4C forecasted",
        "action_checklist": [
            "Light irrigation before midnight to raise soil thermal mass",
            "Deploy row covers on young seedlings and vegetable nurseries",
            "Check windbreak integrity on western farm boundary",
        ],
        "estimated_cost": 3500.0,
    },
]


class ClimateResilienceService:
    @staticmethod
    def get_default_playbooks() -> list[dict]:
        return list(DEFAULT_CLIMATE_PLAYBOOKS)

    @staticmethod
    def evaluate_farm_resilience(user: User, payload: dict) -> dict:
        farm = FarmRepository.get_by_id(payload["farm_id"])
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)

        season = payload["season"]
        drainage_readiness = payload.get("drainage_readiness_score", 65)

        obs = (
            WeatherObservation.query.filter_by(farm_id=farm.id)
            .order_by(WeatherObservation.observed_date.desc())
            .limit(30)
            .all()
        )
        plots = FarmPlot.query.filter_by(farm_id=farm.id).all()
        budgets = WaterSourceBudget.query.filter_by(farm_id=farm.id).all()

        # Estimate remaining water buffer days from WaterSourceBudget allocation minus WaterConsumptionLog usage
        allocated_liters = sum(float(b.allocated_liters) for b in budgets)
        used_liters = sum(
            float(w.volume_liters) for w in WaterConsumptionLog.query.filter_by(farm_id=farm.id).all()
        )
        remaining_liters = max(0.0, allocated_liters - used_liters)
        mean_et0 = sum(float(o.et0_mm_day) for o in obs) / len(obs) if obs else 4.5
        area_m2 = max(1000.0, float(farm.total_area_acres) * 4046.86)
        daily_demand_liters = mean_et0 * area_m2 * 0.65
        water_buffer_days = round(min(180.0, remaining_liters / max(1.0, daily_demand_liters)), 1)

        # Weather-driven risk factors
        total_rain = sum(float(o.rainfall_mm) for o in obs)
        heavy_rain_days = sum(1 for o in obs if float(o.rainfall_mm) >= 35.0)
        hot_days = sum(1 for o in obs if float(o.temp_max_c) >= 38.0)
        cold_days = sum(1 for o in obs if float(o.temp_min_c) <= 6.0)
        drip_plots = sum(1 for p in plots if p.irrigation_type in {"Drip", "Sprinkler"})
        drip_share = drip_plots / max(1, len(plots))

        drought_risk = 55.0 if not obs else max(10.0, min(95.0, 68.0 - (total_rain * 0.35) - (water_buffer_days * 0.6) - drip_share * 14.0))
        if season == "zaid":
            drought_risk = min(98.0, drought_risk + 12.0)

        flood_risk = max(8.0, min(95.0, 22.0 + heavy_rain_days * 16.0 - (drainage_readiness * 0.2)))
        if season == "kharif":
            flood_risk = min(98.0, flood_risk + 15.0)

        heatwave_risk = max(10.0, min(95.0, 25.0 + hot_days * 11.0 + (12.0 if season == "zaid" else 0.0)))
        frost_risk = max(5.0, min(90.0, 14.0 + cold_days * 15.0 + (14.0 if season == "rabi" else 0.0)))

        weighted_risk = (
            drought_risk * 0.35 + flood_risk * 0.25 + heatwave_risk * 0.25 + frost_risk * 0.15
        )
        resilience_score = round(max(5.0, min(99.0, 100.0 - weighted_risk + drip_share * 8.0)), 2)

        if resilience_score >= 70.0:
            risk_tier = "low"
        elif resilience_score >= 50.0:
            risk_tier = "moderate"
        elif resilience_score >= 30.0:
            risk_tier = "high"
        else:
            risk_tier = "severe"

        recommendations = []
        if drought_risk >= 55.0:
            recommendations.append("Expand drip/sprinkler coverage and pre-position soil moisture mulch.")
        if flood_risk >= 50.0:
            recommendations.append("Clear storm drains and establish raised beds before peak rainfall.")
        if heatwave_risk >= 55.0:
            recommendations.append("Adopt dusk evaporative micro-cooling and adjust sowing window.")
        if frost_risk >= 45.0:
            recommendations.append("Prepare frost fleece and thermal pre-dawn irrigation schedules.")
        if not recommendations:
            recommendations.append("Current farm climate buffer is healthy; maintain weekly weather sync.")

        assessment = ClimateRiskAssessment(
            farm_id=farm.id,
            assessed_by_id=user.id,
            season=season,
            assessment_year=payload.get("assessment_year", 2026),
            drought_risk_score=round(drought_risk, 2),
            flood_risk_score=round(flood_risk, 2),
            heatwave_risk_score=round(heatwave_risk, 2),
            frost_risk_score=round(frost_risk, 2),
            resilience_score=resilience_score,
            risk_tier=risk_tier,
            water_buffer_days=water_buffer_days,
            recommendations_json=recommendations,
            notes=payload.get("notes"),
        )
        db.session.add(assessment)
        db.session.flush()
        AuditService.log(
            action="weather.climate_resilience_evaluated",
            entity_type="climate_risk_assessment",
            entity_id=assessment.id,
            actor=user,
            details={"farm_id": farm.id, "season": season, "resilience_score": resilience_score, "risk_tier": risk_tier},
        )
        db.session.commit()
        return assessment.to_dict()

    @staticmethod
    def list_assessments(user: User, farm_id: int | None = None) -> list[dict]:
        query = ClimateRiskAssessment.query.order_by(ClimateRiskAssessment.created_at.desc())
        if farm_id is not None:
            farm = FarmRepository.get_by_id(farm_id)
            if not farm:
                raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
            FarmService._ensure_farm_read_access(user, farm)
            query = query.filter(ClimateRiskAssessment.farm_id == farm_id)
        else:
            farm_ids = IotService._accessible_farm_ids(user)
            if farm_ids is not None:
                if not farm_ids:
                    return []
                query = query.filter(ClimateRiskAssessment.farm_id.in_(farm_ids))
        return [a.to_dict() for a in query.all()]

    @staticmethod
    def list_plans(user: User, farm_id: int | None = None) -> list[dict]:
        query = ClimateContingencyPlan.query.order_by(ClimateContingencyPlan.created_at.desc())
        if farm_id is not None:
            farm = FarmRepository.get_by_id(farm_id)
            if not farm:
                raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
            FarmService._ensure_farm_read_access(user, farm)
            query = query.filter(ClimateContingencyPlan.farm_id == farm_id)
        else:
            farm_ids = IotService._accessible_farm_ids(user)
            if farm_ids is not None:
                if not farm_ids:
                    return []
                query = query.filter(ClimateContingencyPlan.farm_id.in_(farm_ids))
        return [p.to_dict() for p in query.all()]

    @staticmethod
    def create_plan(user: User, payload: dict) -> dict:
        farm = FarmRepository.get_by_id(payload["farm_id"])
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)

        assess_id = payload.get("assessment_id")
        if assess_id is not None:
            assess = db.session.get(ClimateRiskAssessment, assess_id)
            if not assess or assess.farm_id != farm.id:
                raise ApiError("Assessment does not belong to selected farm.", status_code=400, code="INVALID_ASSESSMENT")

        plan = ClimateContingencyPlan(
            assessment_id=assess_id,
            farm_id=farm.id,
            created_by_id=user.id,
            hazard_type=payload["hazard_type"],
            title=payload["title"].strip(),
            trigger_condition=payload["trigger_condition"].strip(),
            action_checklist_json=list(payload["action_checklist"]),
            estimated_cost=payload.get("estimated_cost", 0.0),
            mitigation_status="planned",
        )
        db.session.add(plan)
        db.session.flush()
        AuditService.log(
            action="weather.contingency_plan_created",
            entity_type="climate_contingency_plan",
            entity_id=plan.id,
            actor=user,
            details={"farm_id": farm.id, "hazard_type": plan.hazard_type},
        )
        db.session.commit()
        return plan.to_dict()

    @staticmethod
    def transition_plan(user: User, plan_id: int, target_status: str, outcome_notes: str | None = None) -> dict:
        plan = db.session.get(ClimateContingencyPlan, plan_id)
        if not plan:
            raise ApiError("Contingency plan not found.", status_code=404, code="PLAN_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, plan.farm)

        now = utcnow()
        plan.mitigation_status = target_status
        if target_status == "activated" and not plan.activated_at:
            plan.activated_at = now
        elif target_status == "completed":
            plan.completed_at = now
        if outcome_notes:
            plan.outcome_notes = outcome_notes

        AuditService.log(
            action="weather.contingency_plan_transition",
            entity_type="climate_contingency_plan",
            entity_id=plan.id,
            actor=user,
            details={"status": target_status},
        )
        db.session.commit()
        return plan.to_dict()
