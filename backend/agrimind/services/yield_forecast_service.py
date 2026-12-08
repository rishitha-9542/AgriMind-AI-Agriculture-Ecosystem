"""Phase 7A Multi-Factor Quantile Yield Forecasting Service (P10/P50/P90)."""

from __future__ import annotations

from sqlalchemy import func

from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.ai_monitoring import CropYieldForecast
from agrimind.models.disease_intelligence import DiseaseOutbreakAlert
from agrimind.models.farm import Farm, FarmPlot
from agrimind.models.soil import SoilTest
from agrimind.models.weather import WeatherObservation
from agrimind.services.audit_service import AuditService
from agrimind.services.farm_service import FarmService
from agrimind.services.iot_service import IotService
from ml.inference.yield_predictor import forecast_crop_yield_bands


class YieldForecastService:
    """Computes and stores P10/P50/P90 yield forecasts integrating soil, weather, and outbreaks."""

    @staticmethod
    def generate_forecast(user, payload: dict) -> dict:
        plot_id = payload.get("plot_id")
        if not isinstance(plot_id, int) or plot_id < 1:
            raise ApiError("Valid plot_id is required.", status_code=400, code="INVALID_PLOT")

        plot = db.session.get(FarmPlot, plot_id)
        if plot is None:
            raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
        farm = db.session.get(Farm, plot.farm_id)
        if farm is None:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_read_access(user, farm)

        crop_name = str(payload.get("crop_name") or plot.current_crop or "").strip()
        if not crop_name:
            raise ApiError("crop_name is required.", status_code=400, code="CROP_REQUIRED")

        area_acres = float(payload.get("area_acres") or plot.area_acres or 1.0)
        if area_acres <= 0:
            raise ApiError("area_acres must be positive.", status_code=400, code="INVALID_AREA")

        latest_soil = (
            SoilTest.query.filter_by(plot_id=plot.id)
            .order_by(SoilTest.sample_date.desc(), SoilTest.id.desc())
            .first()
        )
        weather_rows = (
            WeatherObservation.query.filter_by(farm_id=farm.id)
            .order_by(WeatherObservation.observed_date.desc())
            .limit(30)
            .all()
        )
        active_outbreaks = DiseaseOutbreakAlert.query.filter(
            DiseaseOutbreakAlert.status == "active",
            (DiseaseOutbreakAlert.farm_id == farm.id)
            | (func.lower(DiseaseOutbreakAlert.district) == (farm.district or "").lower()),
        ).count()

        rainfall_mm = (
            round(sum(float(w.rainfall_mm or 0.0) for w in weather_rows), 1)
            if weather_rows
            else float(payload.get("rainfall_mm") or 420.0)
        )
        gdd_acc = (
            round(sum(float(w.gdd_base10 or 0.0) for w in weather_rows), 1)
            if weather_rows
            else payload.get("gdd_accumulated")
        )

        irrigated_flag = (
            bool(payload["irrigated"])
            if "irrigated" in payload and payload["irrigated"] is not None
            else (plot.irrigation_type or "").lower() not in {"rainfed", "none"}
        )

        bands = forecast_crop_yield_bands(
            crop_name=crop_name,
            area_acres=area_acres,
            nitrogen_kg_ha=float(latest_soil.nitrogen_kg_ha) if latest_soil else 82.0,
            phosphorus_kg_ha=float(latest_soil.phosphorus_kg_ha) if latest_soil else 38.0,
            potassium_kg_ha=float(latest_soil.potassium_kg_ha) if latest_soil else 52.0,
            soil_ph=float(latest_soil.ph) if latest_soil else 6.6,
            gdd_accumulated=gdd_acc,
            rainfall_mm=rainfall_mm,
            active_outbreaks=active_outbreaks,
            irrigated=irrigated_flag,
        )

        factors = {
            "soil_source": "plot_lab_test" if latest_soil else "agronomic_baseline",
            "soil_sample_date": latest_soil.sample_date.isoformat() if latest_soil else None,
            "weather_observations_used": len(weather_rows),
            "rainfall_mm_window": rainfall_mm,
            "gdd_accumulated": gdd_acc,
            "active_outbreaks": active_outbreaks,
            "irrigated": irrigated_flag,
            "fertility_multiplier": bands["fertility_multiplier"],
            "moisture_multiplier": bands["moisture_multiplier"],
            "disease_penalty_multiplier": bands["disease_penalty_multiplier"],
            "yield_gap_advice": bands["yield_gap_advice"],
        }

        record = CropYieldForecast(
            farm_id=farm.id,
            plot_id=plot.id,
            created_by_id=user.id,
            crop_name=crop_name,
            area_acres=area_acres,
            p10_kg_per_acre=bands["p10_kg_per_acre"],
            p50_kg_per_acre=bands["p50_kg_per_acre"],
            p90_kg_per_acre=bands["p90_kg_per_acre"],
            p50_total_kg=bands["p50_total_kg"],
            estimated_revenue_inr_p50=bands["estimated_revenue_inr_p50"],
            uncertainty_band_pct=bands["uncertainty_band_pct"],
            factors_json=factors,
        )
        db.session.add(record)
        db.session.flush()
        AuditService.log(
            action="ai.yield_forecast.created",
            entity_type="crop_yield_forecast",
            entity_id=record.id,
            actor=user,
            details={"plot_id": plot.id, "crop_name": crop_name, "p50_kg_per_acre": bands["p50_kg_per_acre"]},
        )
        db.session.commit()
        return record.to_dict()

    @staticmethod
    def list_forecasts(user, farm_id: int | None = None, plot_id: int | None = None) -> list[dict]:
        query = CropYieldForecast.query
        accessible = IotService._accessible_farm_ids(user)
        if farm_id is not None:
            farm = db.session.get(Farm, farm_id)
            if farm is None:
                raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
            FarmService._ensure_farm_read_access(user, farm)
            query = query.filter(CropYieldForecast.farm_id == farm_id)
        elif accessible is not None:
            if not accessible:
                return []
            query = query.filter(CropYieldForecast.farm_id.in_(accessible))

        if plot_id is not None:
            query = query.filter(CropYieldForecast.plot_id == plot_id)

        rows = query.order_by(CropYieldForecast.created_at.desc(), CropYieldForecast.id.desc()).limit(50).all()
        return [row.to_dict() for row in rows]
