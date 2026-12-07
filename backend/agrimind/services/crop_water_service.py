"""Deterministic FAO-56 / Hargreaves-based local Crop Water Requirement Engine."""

import math

from agrimind.common.errors import ApiError
from agrimind.models.user import User
from agrimind.repositories.farm_repository import PlotRepository
from agrimind.services.farm_service import FarmService

CROP_KC_TABLE = {
    "rice": {"initial": 1.05, "development": 1.15, "mid_season": 1.20, "late_season": 0.90},
    "wheat": {"initial": 0.40, "development": 0.80, "mid_season": 1.15, "late_season": 0.40},
    "maize": {"initial": 0.40, "development": 0.85, "mid_season": 1.20, "late_season": 0.60},
    "cotton": {"initial": 0.35, "development": 0.75, "mid_season": 1.15, "late_season": 0.70},
    "sugarcane": {"initial": 0.45, "development": 0.90, "mid_season": 1.25, "late_season": 0.75},
    "soybean": {"initial": 0.40, "development": 0.80, "mid_season": 1.15, "late_season": 0.50},
    "tomato": {"initial": 0.60, "development": 0.85, "mid_season": 1.15, "late_season": 0.80},
    "potato": {"initial": 0.50, "development": 0.80, "mid_season": 1.15, "late_season": 0.75},
    "default": {"initial": 0.45, "development": 0.80, "mid_season": 1.10, "late_season": 0.65},
}

METHOD_EFFICIENCY = {
    "Drip": 0.90,
    "Sprinkler": 0.78,
    "Manual": 0.75,
    "Furrow": 0.65,
    "Canal": 0.60,
    "Flood": 0.55,
    "Rainfed": 1.00,
    "Borewell": 0.82,
}

SOIL_INTERVAL_DAYS = {
    "Sandy": 2,
    "Red": 3,
    "Loamy": 3,
    "Alluvial": 3,
    "Silty": 4,
    "Clay": 4,
    "Black Cotton": 5,
    "Peaty": 4,
}


class CropWaterEngine:
    """Computes daily evapotranspiration, net crop water demand, and irrigation event volume locally."""

    @classmethod
    def calculate(cls, user: User, payload: dict) -> dict:
        plot = None
        if payload.get("plot_id") is not None:
            plot = PlotRepository.get_by_id(payload["plot_id"])
            if not plot:
                raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
            FarmService._ensure_farm_read_access(user, plot.farm)

        crop_name = (payload.get("crop_name") or (plot.current_crop if plot else None) or "wheat").strip()
        crop_key = crop_name.lower()
        growth_stage = payload.get("growth_stage", "mid_season")
        area_acres = float(payload.get("area_acres") or (plot.area_acres if plot else 1.0))
        soil_type = payload.get("soil_type") or (plot.soil_type if plot else "Loamy")
        method = payload.get("irrigation_method") or (plot.irrigation_type if plot else "Drip")

        t_min = float(payload.get("temp_min_c", 18.0))
        t_max = float(payload.get("temp_max_c", 32.0))
        if t_max < t_min:
            raise ApiError("temp_max_c must be >= temp_min_c.", status_code=422, code="VALIDATION_ERROR")

        humidity = float(payload.get("humidity_pct", 55.0))
        wind_kmh = float(payload.get("wind_speed_kmh", 8.0))
        rainfall_mm_day = float(payload.get("rainfall_mm_day", 0.0))
        moisture_pct = payload.get("soil_moisture_pct")

        t_mean = (t_min + t_max) / 2.0
        t_range = max(2.0, t_max - t_min)

        # Hargreaves-inspired ET0 modified cleanly by local humidity & wind terms (mm/day)
        ra_proxy = 14.5  # Extraterrestrial radiation proxy MJ/m2/day converted via 0.408 factor
        humidity_factor = max(0.65, 1.15 - (humidity / 200.0))
        wind_factor = min(1.30, 0.92 + (wind_kmh * 0.012))
        et0_raw = 0.0023 * (t_mean + 17.8) * math.sqrt(t_range) * (ra_proxy * 0.408) * humidity_factor * wind_factor
        et0_mm_day = round(max(1.2, min(12.5, et0_raw)), 2)

        kc_map = CROP_KC_TABLE.get(crop_key, CROP_KC_TABLE["default"])
        kc = kc_map.get(growth_stage, 1.0)
        etc_mm_day = round(et0_mm_day * kc, 2)

        effective_rain = round(rainfall_mm_day * 0.70, 2)
        net_mm_day = round(max(0.0, etc_mm_day - effective_rain), 2)

        # Apply moisture trigger adjustment if current soil moisture is known
        moisture_multiplier = 1.0
        advisory_notes = []
        if moisture_pct is not None:
            m = float(moisture_pct)
            if m >= 65.0:
                moisture_multiplier = 0.25
                advisory_notes.append("Soil moisture is currently ample (>=65%); defer heavy irrigation.")
            elif m >= 50.0:
                moisture_multiplier = 0.75
            elif m < 25.0:
                moisture_multiplier = 1.15
                advisory_notes.append("Soil moisture is critically low (<25%); prioritize next irrigation cycle.")

        net_mm_day = round(net_mm_day * moisture_multiplier, 2)
        efficiency = METHOD_EFFICIENCY.get(method, 0.75)
        gross_mm_day = round(net_mm_day / efficiency, 2) if net_mm_day > 0 else 0.0

        # 1 mm across 1 acre (4,046.86 m^2) = 4,046.86 liters
        area_m2 = area_acres * 4046.86
        daily_liters = round(gross_mm_day * area_m2, 1)
        interval_days = SOIL_INTERVAL_DAYS.get(soil_type, 3)
        if method == "Drip":
            interval_days = max(1, interval_days - 1)
        liters_per_event = round(daily_liters * interval_days, 1)

        if net_mm_day == 0:
            advisory_notes.append("Effective rainfall covers daily crop ETc; pause scheduled irrigation to save water.")
        else:
            advisory_notes.append(
                f"Apply {liters_per_event:,.1f} L every {interval_days} day(s) using {method} ({round(efficiency * 100)}% efficiency)."
            )

        return {
            "plot_id": plot.id if plot else None,
            "plot_name": plot.name if plot else None,
            "crop_name": crop_name,
            "growth_stage": growth_stage,
            "area_acres": round(area_acres, 2),
            "soil_type": soil_type,
            "irrigation_method": method,
            "application_efficiency_pct": round(efficiency * 100, 1),
            "et0_mm_day": et0_mm_day,
            "crop_coefficient_kc": kc,
            "etc_mm_day": etc_mm_day,
            "effective_rainfall_mm_day": effective_rain,
            "net_irrigation_mm_day": net_mm_day,
            "gross_irrigation_mm_day": gross_mm_day,
            "recommended_daily_liters": daily_liters,
            "recommended_interval_days": interval_days,
            "recommended_liters_per_event": liters_per_event,
            "weekly_liters_estimate": round(daily_liters * 7, 1),
            "advisory_notes": advisory_notes,
        }
