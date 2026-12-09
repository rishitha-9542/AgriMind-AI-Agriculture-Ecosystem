"""Phase 9 Agronomy Nutrient Prescriptions, Pest IPM & Seed Certification Service."""

from __future__ import annotations

import uuid

from ml.inference.nutrient_uptake_solver import SoilNutrientState, optimize_field_nutrition
from ml.inference.pest_gdd_lifecycle import simulate_pest_lifecycle
from ml.inference.seed_viability_model import predict_seed_germination

from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.agronomy_prescriptions import (
    NutrientBlendPrescription,
    PestIpmAlert,
    SeedLotCertification,
)
from agrimind.models.soil import SoilTest
from agrimind.models.user import User
from agrimind.repositories.farm_repository import FarmRepository, PlotRepository
from agrimind.services.farm_service import FarmService
from agrimind.services.iot_service import IotService


class AgronomyPrescriptionService:
    @staticmethod
    def generate_nutrient_blend(user: User, payload: dict) -> dict:
        plot = PlotRepository.get_by_id(payload["plot_id"])
        if not plot:
            raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
        FarmService._ensure_plot_write_access(user, plot.farm)

        latest_soil = (
            SoilTest.query.filter_by(plot_id=plot.id)
            .order_by(SoilTest.sample_date.desc(), SoilTest.id.desc())
            .first()
        )
        soil_state = SoilNutrientState(
            available_n_kg_ha=float(payload.get("nitrogen_kg_ha") or (latest_soil.nitrogen_kg_ha if latest_soil and latest_soil.nitrogen_kg_ha else 150.0)),
            available_p_kg_ha=float(payload.get("phosphorus_kg_ha") or (latest_soil.phosphorus_kg_ha if latest_soil and latest_soil.phosphorus_kg_ha else 14.0)),
            available_k_kg_ha=float(payload.get("potassium_kg_ha") or (latest_soil.potassium_kg_ha if latest_soil and latest_soil.potassium_kg_ha else 120.0)),
            ph=float(payload.get("ph") or (latest_soil.ph if latest_soil and latest_soil.ph else 6.8)),
            organic_carbon_pct=float(payload.get("organic_carbon_pct") or (latest_soil.organic_carbon_pct if latest_soil and latest_soil.organic_carbon_pct else 0.55)),
        )
        area_ha = float(payload.get("area_ha") or round(float(plot.area_acres) * 0.404686, 3))
        crop = payload.get("crop_name") or plot.current_crop or "wheat"
        target_y = float(payload.get("target_yield_t_ha", 5.0))
        plan = optimize_field_nutrition(crop, target_y, soil_state, area_ha=area_ha)

        rec = NutrientBlendPrescription(
            farm_id=plot.farm_id,
            plot_id=plot.id,
            created_by_id=user.id,
            crop_name=crop,
            target_yield_t_ha=target_y,
            area_ha=area_ha,
            total_product_kg=plan["fertilizer_blend"]["total_product_kg"],
            estimated_cost_inr=plan["fertilizer_blend"]["total_estimated_cost_inr"],
            deficit_json=plan["total_field_deficit_kg"],
            blend_json=plan["fertilizer_blend"],
        )
        db.session.add(rec)
        db.session.commit()
        return rec.to_dict()

    @staticmethod
    def list_nutrient_blends(user: User, plot_id: int | None = None) -> list[dict]:
        query = NutrientBlendPrescription.query.order_by(NutrientBlendPrescription.id.desc())
        if plot_id is not None:
            plot = PlotRepository.get_by_id(plot_id)
            if not plot:
                raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
            FarmService._ensure_plot_read_access(user, plot.farm)
            query = query.filter(NutrientBlendPrescription.plot_id == plot_id)
        else:
            farm_ids = IotService._accessible_farm_ids(user)
            if farm_ids is not None:
                if not farm_ids:
                    return []
                query = query.filter(NutrientBlendPrescription.farm_id.in_(farm_ids))
        return [r.to_dict() for r in query.limit(50).all()]

    @staticmethod
    def evaluate_pest_ipm(user: User, payload: dict) -> dict:
        plot = PlotRepository.get_by_id(payload["plot_id"])
        if not plot:
            raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
        FarmService._ensure_plot_write_access(user, plot.farm)

        try:
            sim = simulate_pest_lifecycle(
                payload["pest_key"],
                payload.get("daily_temps") or [{"t_min_c": 18.0, "t_max_c": 31.0} for _ in range(7)],
                starting_gdd=float(payload.get("starting_gdd", 0.0)),
            )
        except ValueError as exc:
            raise ApiError(str(exc), status_code=400, code="UNSUPPORTED_PEST") from exc

        alert = PestIpmAlert(
            farm_id=plot.farm_id,
            plot_id=plot.id,
            created_by_id=user.id,
            pest_key=sim["pest_key"],
            generation_number=sim["generation_number"],
            cumulative_gdd=sim["cumulative_gdd"],
            current_stage=sim["current_stage"],
            action_urgency=sim["action_urgency"],
            ipm_guidance=sim["ipm_guidance"],
        )
        db.session.add(alert)
        db.session.commit()
        return alert.to_dict()

    @staticmethod
    def list_pest_alerts(user: User) -> list[dict]:
        query = PestIpmAlert.query.order_by(PestIpmAlert.id.desc())
        farm_ids = IotService._accessible_farm_ids(user)
        if farm_ids is not None:
            if not farm_ids:
                return []
            query = query.filter(PestIpmAlert.farm_id.in_(farm_ids))
        return [a.to_dict() for a in query.limit(50).all()]

    @staticmethod
    def certify_seed_lot(user: User, payload: dict) -> dict:
        farm = FarmRepository.get_by_id(payload["farm_id"])
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)

        res = predict_seed_germination(
            crop=payload["crop"],
            initial_germination_pct=float(payload["initial_germination_pct"]),
            moisture_pct=float(payload["moisture_pct"]),
            storage_temp_c=float(payload["storage_temp_c"]),
            storage_days=int(payload["storage_days"]),
        )
        cert = SeedLotCertification(
            farm_id=farm.id,
            certified_by_id=user.id,
            lot_code=(payload.get("lot_code") or f"SEED-{uuid.uuid4().hex[:6].upper()}").strip().upper(),
            crop=payload["crop"],
            initial_germination_pct=res["initial_germination_pct"],
            predicted_germination_pct=res["current_germination_pct"],
            moisture_pct=float(payload["moisture_pct"]),
            storage_temp_c=float(payload["storage_temp_c"]),
            storage_days=int(payload["storage_days"]),
            remaining_certified_days=res["remaining_certified_days"],
            certified_viable=res["certified_viable"],
            recommended_action=res["recommended_action"],
        )
        db.session.add(cert)
        db.session.commit()
        return cert.to_dict()

    @staticmethod
    def list_seed_certifications(user: User) -> list[dict]:
        query = SeedLotCertification.query.order_by(SeedLotCertification.id.desc())
        farm_ids = IotService._accessible_farm_ids(user)
        if farm_ids is not None:
            if not farm_ids:
                return []
            query = query.filter(SeedLotCertification.farm_id.in_(farm_ids))
        return [s.to_dict() for s in query.limit(50).all()]
