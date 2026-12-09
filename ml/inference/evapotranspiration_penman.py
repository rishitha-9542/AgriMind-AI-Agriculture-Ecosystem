"""FAO-56 Penman-Monteith reference evapotranspiration (ET0) and water balance engine."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import math
from typing import Sequence

STEFAN_BOLTZMANN = 4.903e-9  # MJ K^-4 m^-2 day^-1
SOLAR_CONSTANT = 0.0820  # MJ m^-2 min^-1

CROP_STAGE_KC: dict[str, dict[str, float]] = {
    "rice": {"initial": 1.05, "development": 1.15, "mid": 1.20, "late": 0.90},
    "wheat": {"initial": 0.35, "development": 0.75, "mid": 1.15, "late": 0.45},
    "maize": {"initial": 0.30, "development": 0.70, "mid": 1.20, "late": 0.60},
    "cotton": {"initial": 0.35, "development": 0.75, "mid": 1.15, "late": 0.70},
    "sugarcane": {"initial": 0.40, "development": 0.85, "mid": 1.25, "late": 0.75},
    "tomato": {"initial": 0.60, "development": 0.85, "mid": 1.15, "late": 0.80},
    "potato": {"initial": 0.50, "development": 0.80, "mid": 1.15, "late": 0.75},
    "soybean": {"initial": 0.40, "development": 0.80, "mid": 1.15, "late": 0.50},
    "groundnut": {"initial": 0.40, "development": 0.75, "mid": 1.15, "late": 0.60},
    "onion": {"initial": 0.70, "development": 0.85, "mid": 1.05, "late": 0.85},
}

SOIL_HYDRAULIC_PARAMS: dict[str, dict[str, float]] = {
    "Sandy": {"field_capacity_mm_m": 110.0, "wilting_point_mm_m": 45.0, "mad_fraction": 0.45},
    "Loamy": {"field_capacity_mm_m": 250.0, "wilting_point_mm_m": 115.0, "mad_fraction": 0.50},
    "Clay": {"field_capacity_mm_m": 380.0, "wilting_point_mm_m": 220.0, "mad_fraction": 0.45},
    "Alluvial": {"field_capacity_mm_m": 270.0, "wilting_point_mm_m": 125.0, "mad_fraction": 0.50},
    "Black Cotton": {"field_capacity_mm_m": 360.0, "wilting_point_mm_m": 200.0, "mad_fraction": 0.45},
    "Red": {"field_capacity_mm_m": 200.0, "wilting_point_mm_m": 95.0, "mad_fraction": 0.50},
    "Silty": {"field_capacity_mm_m": 290.0, "wilting_point_mm_m": 140.0, "mad_fraction": 0.50},
    "Peaty": {"field_capacity_mm_m": 340.0, "wilting_point_mm_m": 170.0, "mad_fraction": 0.55},
}


@dataclass(frozen=True)
class DailyWeatherInput:
    """Daily meteorological observations required for FAO-56 Penman-Monteith."""

    t_min_c: float
    t_max_c: float
    rh_min_pct: float
    rh_max_pct: float
    wind_speed_2m_ms: float
    solar_radiation_mj_m2: float | None = None
    sunshine_hours: float | None = None
    rainfall_mm: float = 0.0
    day_of_year: int = 180
    latitude_deg: float = 20.0
    elevation_m: float = 250.0


@dataclass(frozen=True)
class PenmanResult:
    """Detailed FAO-56 intermediate diagnostics and daily ET0 output."""

    et0_mm_day: float
    net_radiation_mj_m2: float
    vapor_pressure_deficit_kpa: float
    psychrometric_constant_kpa: float
    slope_vapor_curve_kpa_c: float
    aerodynamic_term_mm: float
    radiation_term_mm: float


def saturation_vapor_pressure(temp_c: float) -> float:
    """Compute saturation vapor pressure e0(T) in kPa via Tetens formula."""
    return 0.6108 * math.exp((17.27 * temp_c) / (temp_c + 237.3))


def atmospheric_pressure_kpa(elevation_m: float) -> float:
    """Compute standard barometric pressure (kPa) at elevation z (meters)."""
    elev = max(-100.0, min(5500.0, float(elevation_m)))
    return 101.3 * (((293.0 - 0.0065 * elev) / 293.0) ** 5.26)


def extraterrestrial_radiation(day_of_year: int, latitude_deg: float) -> tuple[float, float]:
    """Return extraterrestrial radiation Ra (MJ/m2/day) and max daylight hours N."""
    doy = max(1, min(366, int(day_of_year)))
    lat_rad = math.radians(max(-66.5, min(66.5, float(latitude_deg))))
    dr = 1.0 + 0.033 * math.cos((2.0 * math.pi / 365.0) * doy)
    declination = 0.409 * math.sin(((2.0 * math.pi / 365.0) * doy) - 1.39)
    tan_prod = max(-0.999, min(0.999, -math.tan(lat_rad) * math.tan(declination)))
    sunset_hour_angle = math.acos(tan_prod)
    ra = (
        (24.0 * 60.0 / math.pi)
        * SOLAR_CONSTANT
        * dr
        * (
            sunset_hour_angle * math.sin(lat_rad) * math.sin(declination)
            + math.cos(lat_rad) * math.cos(declination) * math.sin(sunset_hour_angle)
        )
    )
    daylight_hours = (24.0 / math.pi) * sunset_hour_angle
    return max(0.5, ra), max(1.0, daylight_hours)


def compute_penman_monteith_et0(obs: DailyWeatherInput, albedo: float = 0.23) -> PenmanResult:
    """Compute daily grass-reference evapotranspiration ET0 (mm/day) per FAO-56 Eq. 6."""
    t_min = float(obs.t_min_c)
    t_max = max(t_min, float(obs.t_max_c))
    t_mean = 0.5 * (t_min + t_max)

    rh_min = max(1.0, min(100.0, float(obs.rh_min_pct)))
    rh_max = max(rh_min, min(100.0, float(obs.rh_max_pct)))
    u2 = max(0.1, float(obs.wind_speed_2m_ms))

    es = 0.5 * (saturation_vapor_pressure(t_max) + saturation_vapor_pressure(t_min))
    ea = 0.5 * (
        saturation_vapor_pressure(t_min) * (rh_max / 100.0)
        + saturation_vapor_pressure(t_max) * (rh_min / 100.0)
    )
    vpd = max(0.0, es - ea)

    delta = (4098.0 * saturation_vapor_pressure(t_mean)) / ((t_mean + 237.3) ** 2)
    pressure = atmospheric_pressure_kpa(obs.elevation_m)
    gamma = 0.000665 * pressure

    ra, daylight_n = extraterrestrial_radiation(obs.day_of_year, obs.latitude_deg)
    if obs.solar_radiation_mj_m2 is not None:
        rs = max(0.5, float(obs.solar_radiation_mj_m2))
    elif obs.sunshine_hours is not None:
        n_sun = max(0.0, min(daylight_n, float(obs.sunshine_hours)))
        rs = (0.25 + 0.50 * (n_sun / daylight_n)) * ra
    else:
        rs = min(0.79 * ra, 0.16 * math.sqrt(max(0.5, t_max - t_min)) * ra)

    rso = (0.75 + 2e-5 * max(0.0, float(obs.elevation_m))) * ra
    rns = (1.0 - albedo) * rs
    rs_rso = max(0.25, min(1.0, rs / max(0.1, rso)))

    t_max_k4 = (t_max + 273.16) ** 4
    t_min_k4 = (t_min + 273.16) ** 4
    rnl = (
        STEFAN_BOLTZMANN
        * 0.5
        * (t_max_k4 + t_min_k4)
        * (0.34 - 0.14 * math.sqrt(max(0.05, ea)))
        * (1.35 * rs_rso - 0.35)
    )
    rn = rns - rnl
    soil_heat_flux = 0.0  # Daily step G ~ 0 per FAO-56

    denom = delta + gamma * (1.0 + 0.34 * u2)
    rad_term = (0.408 * delta * (rn - soil_heat_flux)) / denom
    aero_term = (gamma * (900.0 / (t_mean + 273.0)) * u2 * vpd) / denom
    et0 = max(0.0, rad_term + aero_term)

    return PenmanResult(
        et0_mm_day=round(et0, 3),
        net_radiation_mj_m2=round(rn, 3),
        vapor_pressure_deficit_kpa=round(vpd, 3),
        psychrometric_constant_kpa=round(gamma, 5),
        slope_vapor_curve_kpa_c=round(delta, 4),
        aerodynamic_term_mm=round(aero_term, 3),
        radiation_term_mm=round(rad_term, 3),
    )


def effective_rainfall_usda(rainfall_mm: float) -> float:
    """Compute effective rainfall (mm/day) using USDA Soil Conservation Service curve."""
    r = max(0.0, float(rainfall_mm))
    if r <= 2.0:
        return 0.0
    if r <= 50.0:
        return round(r * 0.82, 2)
    return round(41.0 + (r - 50.0) * 0.55, 2)


def simulate_crop_water_balance(
    weather_series: Sequence[DailyWeatherInput],
    crop_name: str,
    growth_stage: str = "mid",
    soil_type: str = "Loamy",
    root_depth_m: float = 0.8,
    initial_depletion_mm: float = 15.0,
    application_efficiency: float = 0.85,
) -> dict:
    """Simulate daily root-zone soil water depletion and trigger net irrigation events."""
    crop_key = crop_name.strip().lower()
    kc_map = CROP_STAGE_KC.get(crop_key, {"initial": 0.45, "development": 0.80, "mid": 1.15, "late": 0.65})
    kc = kc_map.get(growth_stage.strip().lower(), 1.0)

    soil_cfg = SOIL_HYDRAULIC_PARAMS.get(soil_type, SOIL_HYDRAULIC_PARAMS["Loamy"])
    root_m = max(0.2, min(2.5, float(root_depth_m)))
    taw = (soil_cfg["field_capacity_mm_m"] - soil_cfg["wilting_point_mm_m"]) * root_m
    raw = taw * soil_cfg["mad_fraction"]
    eff = max(0.35, min(0.98, float(application_efficiency)))

    depletion = max(0.0, min(taw, float(initial_depletion_mm)))
    daily_log = []
    total_et0 = 0.0
    total_etc = 0.0
    total_eff_rain = 0.0
    total_net_irr = 0.0
    irrigation_events = 0

    for idx, obs in enumerate(weather_series, start=1):
        pm = compute_penman_monteith_et0(obs)
        etc = pm.et0_mm_day * kc
        eff_rain = effective_rainfall_usda(obs.rainfall_mm)

        depletion = max(0.0, depletion + etc - eff_rain)
        net_irrigation = 0.0
        gross_irrigation = 0.0
        if depletion >= raw:
            net_irrigation = round(depletion, 2)
            gross_irrigation = round(net_irrigation / eff, 2)
            depletion = 0.0
            irrigation_events += 1

        depletion = min(taw, depletion)
        total_et0 += pm.et0_mm_day
        total_etc += etc
        total_eff_rain += eff_rain
        total_net_irr += net_irrigation

        daily_log.append({
            "day": idx,
            "et0_mm": pm.et0_mm_day,
            "etc_mm": round(etc, 3),
            "effective_rainfall_mm": eff_rain,
            "net_irrigation_mm": net_irrigation,
            "gross_irrigation_mm": gross_irrigation,
            "end_depletion_mm": round(depletion, 2),
            "stress_triggered": net_irrigation > 0.0,
            "diagnostics": asdict(pm),
        })

    return {
        "crop": crop_name,
        "growth_stage": growth_stage,
        "kc": kc,
        "soil_type": soil_type,
        "total_available_water_mm": round(taw, 2),
        "readily_available_water_mm": round(raw, 2),
        "application_efficiency": eff,
        "summary": {
            "days": len(weather_series),
            "total_et0_mm": round(total_et0, 2),
            "total_etc_mm": round(total_etc, 2),
            "total_effective_rain_mm": round(total_eff_rain, 2),
            "total_net_irrigation_mm": round(total_net_irr, 2),
            "total_gross_irrigation_mm": round(total_net_irr / eff, 2),
            "irrigation_events": irrigation_events,
            "ending_depletion_mm": round(depletion, 2),
        },
        "daily_schedule": daily_log,
    }
