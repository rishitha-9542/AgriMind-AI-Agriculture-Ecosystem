"""Phase 6 Multi-Season Crop Rotation Planner & Yield Sensitivity Service."""

from pathlib import Path
import sys

from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.crop_rotation import CropRotationPlan, CropRotationSeason
from agrimind.models.farm import PlotHistory
from agrimind.models.soil import SoilTest
from agrimind.models.user import User
from agrimind.repositories.farm_repository import FarmRepository, PlotRepository
from agrimind.services.audit_service import AuditService
from agrimind.services.farm_service import FarmService
from agrimind.services.iot_service import IotService

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.inference.rotation_planner import (  # noqa: E402
    evaluate_rotation_sequence,
    simulate_yield_scenarios,
    suggest_optimal_rotation,
)


class CropRotationService:
    @staticmethod
    def _resolve_soil_baseline(plot_id: int, payload: dict) -> tuple[float, float, float, float, int | None]:
        latest_soil = (
            SoilTest.query.filter_by(plot_id=plot_id)
            .order_by(SoilTest.sample_date.desc(), SoilTest.id.desc())
            .first()
        )
        n_val = payload.get("baseline_nitrogen")
        p_val = payload.get("baseline_phosphorus")
        k_val = payload.get("baseline_potassium")
        ph_val = payload.get("baseline_ph")

        if n_val is None:
            n_val = float(latest_soil.nitrogen_kg_ha) if latest_soil and latest_soil.nitrogen_kg_ha is not None else 55.0
        if p_val is None:
            p_val = float(latest_soil.phosphorus_kg_ha) if latest_soil and latest_soil.phosphorus_kg_ha is not None else 35.0
        if k_val is None:
            k_val = float(latest_soil.potassium_kg_ha) if latest_soil and latest_soil.potassium_kg_ha is not None else 45.0
        if ph_val is None:
            ph_val = float(latest_soil.ph) if latest_soil and latest_soil.ph is not None else 6.7

        soil_test_id = latest_soil.id if latest_soil else None
        return float(n_val), float(p_val), float(k_val), float(ph_val), soil_test_id

    @staticmethod
    def recommend_sequence_for_plot(user: User, plot_id: int) -> dict:
        plot = PlotRepository.get_by_id(plot_id)
        if not plot:
            raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
        FarmService._ensure_farm_read_access(user, plot.farm)

        n_val, p_val, k_val, ph_val, soil_test_id = CropRotationService._resolve_soil_baseline(plot.id, {})
        area_ha = max(0.2, float(plot.area_acres) * 0.404686)
        suggestion = suggest_optimal_rotation(
            current_crop=plot.current_crop,
            baseline_n=n_val,
            baseline_p=p_val,
            baseline_k=k_val,
            area_ha=area_ha,
        )
        return {
            "plot_id": plot.id,
            "plot_name": plot.name,
            "current_crop": plot.current_crop,
            "soil_test_id": soil_test_id,
            "baseline_npk": {"nitrogen": n_val, "phosphorus": p_val, "potassium": k_val, "ph": ph_val},
            "area_ha": round(area_ha, 2),
            **suggestion,
        }

    @staticmethod
    def list_plans(user: User, farm_id: int | None = None, plot_id: int | None = None) -> list[dict]:
        query = CropRotationPlan.query.order_by(CropRotationPlan.created_at.desc())
        if farm_id is not None:
            farm = FarmRepository.get_by_id(farm_id)
            if not farm:
                raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
            FarmService._ensure_farm_read_access(user, farm)
            query = query.filter(CropRotationPlan.farm_id == farm_id)
        else:
            farm_ids = IotService._accessible_farm_ids(user)
            if farm_ids is not None:
                if not farm_ids:
                    return []
                query = query.filter(CropRotationPlan.farm_id.in_(farm_ids))
        if plot_id is not None:
            query = query.filter(CropRotationPlan.plot_id == plot_id)
        return [plan.to_dict() for plan in query.all()]

    @staticmethod
    def create_plan(user: User, payload: dict) -> dict:
        plot = PlotRepository.get_by_id(payload["plot_id"])
        if not plot:
            raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
        FarmService._ensure_plot_write_access(user, plot.farm)

        n_val, p_val, k_val, ph_val, soil_test_id = CropRotationService._resolve_soil_baseline(plot.id, payload)
        crops = [c.strip() for c in payload["crops"]]
        season_labels = payload.get("season_labels") or [f"Season {i + 1}" for i in range(len(crops))]
        area_ha = max(0.2, float(plot.area_acres) * 0.404686)

        evaluation = evaluate_rotation_sequence(
            crops=crops,
            season_labels=season_labels,
            baseline_n=n_val,
            baseline_p=p_val,
            baseline_k=k_val,
            area_ha=area_ha,
        )

        plan = CropRotationPlan(
            farm_id=plot.farm_id,
            plot_id=plot.id,
            soil_test_id=soil_test_id,
            created_by_id=user.id,
            plan_name=payload["plan_name"].strip(),
            planning_horizon_seasons=len(crops),
            baseline_nitrogen=n_val,
            baseline_phosphorus=p_val,
            baseline_potassium=k_val,
            baseline_ph=ph_val,
            rotation_score=evaluation["rotation_score"],
            nitrogen_credit_kg_ha=evaluation["nitrogen_credit_kg_ha"],
            projected_net_margin=evaluation["projected_net_margin"],
            status="draft",
            rationale_json=evaluation["rationale"],
        )
        db.session.add(plan)
        db.session.flush()

        for s in evaluation["seasons"]:
            db.session.add(CropRotationSeason(plan_id=plan.id, **s))

        AuditService.log(
            action="ai.rotation_plan_created",
            entity_type="crop_rotation_plan",
            entity_id=plan.id,
            actor=user,
            details={
                "plot_id": plot.id,
                "rotation_score": evaluation["rotation_score"],
                "crops": crops,
            },
        )
        db.session.commit()
        return plan.to_dict()

    @staticmethod
    def activate_plan(user: User, plan_id: int, apply_first_crop: bool = True) -> dict:
        plan = db.session.get(CropRotationPlan, plan_id)
        if not plan:
            raise ApiError("Crop rotation plan not found.", status_code=404, code="PLAN_NOT_FOUND")
        FarmService._ensure_plot_write_access(user, plan.farm)

        plan.status = "active"
        if apply_first_crop and plan.seasons:
            first_crop = plan.seasons[0].crop_name
            previous_crop = plan.plot.current_crop
            plan.plot.current_crop = first_crop
            db.session.add(
                PlotHistory(
                    plot_id=plan.plot_id,
                    changed_by_id=user.id,
                    event_type="rotation_activated",
                    previous_crop=previous_crop,
                    new_crop=first_crop,
                    notes=f"Activated rotation plan '{plan.plan_name}' (score {plan.rotation_score}/100).",
                )
            )

        AuditService.log(
            action="ai.rotation_plan_activated",
            entity_type="crop_rotation_plan",
            entity_id=plan.id,
            actor=user,
            details={"apply_first_crop": apply_first_crop, "plot_id": plan.plot_id},
        )
        db.session.commit()
        return plan.to_dict()

    @staticmethod
    def simulate_yield(payload: dict) -> dict:
        area_ha = float(payload.get("area_acres", 2.5)) * 0.404686
        return simulate_yield_scenarios(
            crop_name=payload["crop_name"],
            area_ha=area_ha,
            rainfall_deviation_pct=payload.get("rainfall_deviation_pct", 0.0),
            input_cost_inflation_pct=payload.get("input_cost_inflation_pct", 0.0),
            market_price_shift_pct=payload.get("market_price_shift_pct", 0.0),
        )
