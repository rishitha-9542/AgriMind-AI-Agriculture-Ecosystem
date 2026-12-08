"""Phase 6 Agrometeorology Service: ET0, GDD, Spray Windows, Water Balance & Advisory Engine."""

from datetime import timedelta
import math

from agrimind.common.errors import ApiError
from agrimind.common.pagination import paginate_query
from agrimind.extensions import db
from agrimind.models.base import utcnow
from agrimind.models.iot import IotDevice, IotSensorReading
from agrimind.models.irrigation import WaterConsumptionLog
from agrimind.models.user import User
from agrimind.models.weather import MicroclimateThresholdEvent, WeatherAdvisory, WeatherObservation
from agrimind.repositories.farm_repository import FarmRepository, PlotRepository
from agrimind.services.audit_service import AuditService
from agrimind.services.farm_service import FarmService
from agrimind.services.iot_service import IotService


def compute_agromet_indices(
    temp_min_c: float,
    temp_max_c: float,
    humidity_pct: float,
    rainfall_mm: float,
    wind_speed_kmh: float,
    latitude: float | None = None,
) -> dict:
    """Compute Hargreaves ET0 (mm/day), GDD (base 10C), heat stress index, and spray window."""
    t_mean = (temp_min_c + temp_max_c) / 2.0
    t_range = max(0.5, temp_max_c - temp_min_c)

    # Approximate extraterrestrial radiation adjusted slightly by latitude
    ra_mm_equiv = 14.8 if latitude is None else max(9.5, 16.5 - abs(float(latitude)) * 0.14)
    humidity_factor = max(0.65, min(1.2, 1.0 - (humidity_pct - 60.0) * 0.003))
    wind_factor = 1.0 + min(0.25, wind_speed_kmh * 0.006)
    et0 = max(0.4, 0.0023 * (t_mean + 17.8) * math.sqrt(t_range) * ra_mm_equiv * humidity_factor * wind_factor)

    gdd = max(0.0, t_mean - 10.0)
    # Rothfusz-inspired simplified apparent heat stress index for crop canopy planning
    heat_stress = t_mean + max(0.0, (humidity_pct - 50.0) * 0.08) + max(0.0, (temp_max_c - 32.0) * 0.6)

    if rainfall_mm >= 5.0 or wind_speed_kmh > 18.0 or temp_max_c >= 37.0:
        spray_window = "unsafe"
    elif rainfall_mm >= 1.0 or wind_speed_kmh > 12.0 or temp_max_c >= 32.0 or humidity_pct < 35.0:
        spray_window = "caution"
    else:
        spray_window = "optimal"

    return {
        "et0_mm_day": round(et0, 2),
        "gdd_base10": round(gdd, 2),
        "heat_stress_index": round(heat_stress, 2),
        "spray_window_status": spray_window,
    }


class WeatherService:
    @staticmethod
    def _auto_generate_advisories(user: User, obs: WeatherObservation) -> list[WeatherAdvisory]:
        alerts = []
        observed = obs.observed_date
        tmax = float(obs.temp_max_c)
        tmin = float(obs.temp_min_c)
        rain = float(obs.rainfall_mm)
        wind = float(obs.wind_speed_kmh)
        et0 = float(obs.et0_mm_day)

        if tmax >= 39.0:
            alerts.append(
                (
                    "heatwave_alert",
                    "critical" if tmax >= 42.0 else "warning",
                    f"Heatwave stress risk ({tmax:.1f}°C max)",
                    "Schedule early morning/evening pulse irrigation and apply organic mulching to curb canopy evapotranspiration.",
                )
            )
        if tmin <= 4.0:
            alerts.append(
                (
                    "frost_warning",
                    "critical" if tmin <= 1.0 else "warning",
                    f"Frost risk overnight ({tmin:.1f}°C min)",
                    "Run light sprinkler protection before dawn and cover nursery beds with crop fleece.",
                )
            )
        if rain >= 45.0:
            alerts.append(
                (
                    "heavy_rain_drainage",
                    "critical" if rain >= 80.0 else "warning",
                    f"Heavy rainfall logged ({rain:.1f} mm)",
                    "Inspect field bunds and clear drainage channels; defer nitrogen top-dressing and foliar sprays.",
                )
            )
        if wind >= 22.0:
            alerts.append(
                (
                    "spray_drift_hazard",
                    "warning",
                    f"High wind speed ({wind:.1f} km/h) — spray drift hazard",
                    "Suspend herbicide/fungicide boom spraying until wind drops below 12 km/h.",
                )
            )
        if et0 >= 6.8 and rain < 2.0:
            alerts.append(
                (
                    "high_evapotranspiration",
                    "warning",
                    f"High crop ET0 demand ({et0:.2f} mm/day)",
                    "Increase drip runtime by 15-20% to prevent root-zone moisture depletion.",
                )
            )

        created: list[WeatherAdvisory] = []
        for adv_type, severity, headline, action in alerts:
            adv = WeatherAdvisory(
                farm_id=obs.farm_id,
                observation_id=obs.id,
                issued_by_id=user.id,
                advisory_type=adv_type,
                severity=severity,
                valid_from=observed,
                valid_until=observed + timedelta(days=2),
                headline=headline,
                recommended_action=action,
                status="active",
            )
            db.session.add(adv)
            created.append(adv)
        return created

    @staticmethod
    def list_observations(
        user: User,
        page: int,
        per_page: int,
        farm_id: int | None = None,
        record_kind: str | None = None,
    ) -> dict:
        query = WeatherObservation.query.order_by(
            WeatherObservation.observed_date.desc(), WeatherObservation.id.desc()
        )
        if farm_id is not None:
            farm = FarmRepository.get_by_id(farm_id)
            if not farm:
                raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
            FarmService._ensure_farm_read_access(user, farm)
            query = query.filter(WeatherObservation.farm_id == farm_id)
        else:
            farm_ids = IotService._accessible_farm_ids(user)
            if farm_ids is not None:
                if not farm_ids:
                    return {
                        "items": [],
                        "pagination": {"page": page, "per_page": per_page, "total": 0, "pages": 0},
                    }
                query = query.filter(WeatherObservation.farm_id.in_(farm_ids))
        if record_kind:
            query = query.filter(WeatherObservation.record_kind == record_kind)
        return paginate_query(query, lambda item: item.to_dict(), page, per_page)

    @staticmethod
    def log_observation(user: User, payload: dict) -> dict:
        farm = FarmRepository.get_by_id(payload["farm_id"])
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)

        indices = compute_agromet_indices(
            temp_min_c=payload["temp_min_c"],
            temp_max_c=payload["temp_max_c"],
            humidity_pct=payload["humidity_pct"],
            rainfall_mm=payload.get("rainfall_mm", 0.0),
            wind_speed_kmh=payload.get("wind_speed_kmh", 6.0),
            latitude=float(farm.latitude) if farm.latitude is not None else None,
        )

        obs = WeatherObservation(
            farm_id=farm.id,
            recorded_by_id=user.id,
            observed_date=payload["observed_date"],
            record_kind=payload.get("record_kind", "observed"),
            source=payload.get("source", "farm_station"),
            temp_min_c=payload["temp_min_c"],
            temp_max_c=payload["temp_max_c"],
            humidity_pct=payload["humidity_pct"],
            rainfall_mm=payload.get("rainfall_mm", 0.0),
            wind_speed_kmh=payload.get("wind_speed_kmh", 6.0),
            solar_radiation_mj_m2=payload.get("solar_radiation_mj_m2"),
            et0_mm_day=indices["et0_mm_day"],
            gdd_base10=indices["gdd_base10"],
            heat_stress_index=indices["heat_stress_index"],
            spray_window_status=indices["spray_window_status"],
            notes=payload.get("notes"),
        )
        db.session.add(obs)
        db.session.flush()
        advisories = WeatherService._auto_generate_advisories(user, obs)

        AuditService.log(
            action="weather.observation_logged",
            entity_type="weather_observation",
            entity_id=obs.id,
            actor=user,
            details={
                "farm_id": farm.id,
                "observed_date": obs.observed_date.isoformat(),
                "spray_window": obs.spray_window_status,
                "advisories_created": len(advisories),
            },
        )
        db.session.commit()
        data = obs.to_dict()
        data["generated_advisories"] = [a.to_dict() for a in advisories]
        return data

    @staticmethod
    def sync_from_iot_weather_node(user: User, farm_id: int) -> dict:
        farm = FarmRepository.get_by_id(farm_id)
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)

        readings = (
            IotSensorReading.query.join(IotDevice, IotSensorReading.device_id == IotDevice.id)
            .filter(IotSensorReading.farm_id == farm.id, IotSensorReading.air_temp_c.isnot(None))
            .order_by(IotSensorReading.recorded_at.desc())
            .limit(24)
            .all()
        )
        if not readings:
            raise ApiError(
                "No IoT air-temperature readings found on this farm to sync.",
                status_code=400,
                code="NO_IOT_WEATHER_DATA",
            )

        temps = [float(r.air_temp_c) for r in readings if r.air_temp_c is not None]
        humidities = [float(r.humidity_pct) for r in readings if r.humidity_pct is not None]
        rains = [float(r.rainfall_mm) for r in readings if r.rainfall_mm is not None]
        payload = {
            "farm_id": farm.id,
            "observed_date": readings[0].recorded_at.date(),
            "record_kind": "observed",
            "source": "iot_node",
            "temp_min_c": min(temps),
            "temp_max_c": max(temps),
            "humidity_pct": round(sum(humidities) / len(humidities), 2) if humidities else 60.0,
            "rainfall_mm": round(sum(rains), 2) if rains else 0.0,
            "wind_speed_kmh": 7.5,
            "notes": f"Aggregated from {len(readings)} IoT telemetry reading(s).",
        }
        return WeatherService.log_observation(user, payload)

    @staticmethod
    def list_advisories(user: User, farm_id: int | None = None, status: str | None = None) -> list[dict]:
        query = WeatherAdvisory.query.order_by(WeatherAdvisory.valid_from.desc(), WeatherAdvisory.id.desc())
        if farm_id is not None:
            farm = FarmRepository.get_by_id(farm_id)
            if not farm:
                raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
            FarmService._ensure_farm_read_access(user, farm)
            query = query.filter(WeatherAdvisory.farm_id == farm_id)
        else:
            farm_ids = IotService._accessible_farm_ids(user)
            if farm_ids is not None:
                if not farm_ids:
                    return []
                query = query.filter(WeatherAdvisory.farm_id.in_(farm_ids))
        if status:
            query = query.filter(WeatherAdvisory.status == status)
        return [item.to_dict() for item in query.all()]

    @staticmethod
    def create_advisory(user: User, payload: dict) -> dict:
        farm = FarmRepository.get_by_id(payload["farm_id"])
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)

        plot_id = payload.get("plot_id")
        if plot_id is not None:
            plot = PlotRepository.get_by_id(plot_id)
            if not plot or plot.farm_id != farm.id:
                raise ApiError("Plot does not belong to selected farm.", status_code=400, code="INVALID_PLOT")

        adv = WeatherAdvisory(
            farm_id=farm.id,
            plot_id=plot_id,
            issued_by_id=user.id,
            advisory_type=payload["advisory_type"],
            severity=payload.get("severity", "warning"),
            valid_from=payload["valid_from"],
            valid_until=payload["valid_until"],
            headline=payload["headline"].strip(),
            recommended_action=payload["recommended_action"].strip(),
            status="active",
        )
        db.session.add(adv)
        db.session.flush()
        AuditService.log(
            action="weather.advisory_issued",
            entity_type="weather_advisory",
            entity_id=adv.id,
            actor=user,
            details={"farm_id": farm.id, "advisory_type": adv.advisory_type, "severity": adv.severity},
        )
        db.session.commit()
        return adv.to_dict()

    @staticmethod
    def transition_advisory(user: User, advisory_id: int, target_status: str) -> dict:
        adv = db.session.get(WeatherAdvisory, advisory_id)
        if not adv:
            raise ApiError("Weather advisory not found.", status_code=404, code="ADVISORY_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, adv.farm)
        adv.status = target_status
        if target_status == "acknowledged":
            adv.acknowledged_at = utcnow()
            adv.acknowledged_by_id = user.id
        AuditService.log(
            action=f"weather.advisory_{target_status}",
            entity_type="weather_advisory",
            entity_id=adv.id,
            actor=user,
            details={"status": target_status},
        )
        db.session.commit()
        return adv.to_dict()

    @staticmethod
    def get_farm_weather_summary(user: User, farm_id: int, days: int = 14) -> dict:
        farm = FarmRepository.get_by_id(farm_id)
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_read_access(user, farm)

        window = max(3, min(days, 60))
        observations = (
            WeatherObservation.query.filter_by(farm_id=farm.id)
            .order_by(WeatherObservation.observed_date.desc())
            .limit(window)
            .all()
        )
        ordered = list(reversed(observations))
        total_rain = round(sum(float(o.rainfall_mm) for o in ordered), 2)
        total_et0 = round(sum(float(o.et0_mm_day) for o in ordered), 2)
        cum_gdd = round(sum(float(o.gdd_base10) for o in ordered), 2)
        mean_et0 = round(total_et0 / len(ordered), 2) if ordered else 0.0

        # Water balance check against recent irrigation volume
        cutoff = utcnow().date() - timedelta(days=window)
        water_logs = WaterConsumptionLog.query.filter(
            WaterConsumptionLog.farm_id == farm.id, WaterConsumptionLog.irrigated_date >= cutoff
        ).all()
        total_irrigation_liters = sum(float(w.volume_liters) for w in water_logs)
        area_m2 = max(1.0, float(farm.total_area_acres) * 4046.86)
        irrigation_mm_equiv = round(total_irrigation_liters / area_m2, 2)
        water_balance_mm = round((total_rain + irrigation_mm_equiv) - total_et0, 2)

        active_advisories = WeatherAdvisory.query.filter_by(farm_id=farm.id, status="active").count()

        return {
            "farm_id": farm.id,
            "farm_name": farm.name,
            "observation_count": len(ordered),
            "total_rainfall_mm": total_rain,
            "total_et0_mm": total_et0,
            "mean_et0_mm_day": mean_et0,
            "cumulative_gdd_base10": cum_gdd,
            "irrigation_mm_equiv": irrigation_mm_equiv,
            "net_water_balance_mm": water_balance_mm,
            "latest_spray_window": ordered[-1].spray_window_status if ordered else None,
            "active_advisories": active_advisories,
            "series": [o.to_dict() for o in ordered],
        }

    @staticmethod
    def scan_farm_extremes(user: User, farm_id: int) -> dict:
        farm = FarmRepository.get_by_id(farm_id)
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)

        obs = (
            WeatherObservation.query.filter_by(farm_id=farm.id)
            .order_by(WeatherObservation.observed_date.desc(), WeatherObservation.id.desc())
            .first()
        )
        iot_recent = (
            IotSensorReading.query.filter_by(farm_id=farm.id)
            .order_by(IotSensorReading.recorded_at.desc(), IotSensorReading.id.desc())
            .limit(12)
            .all()
        )

        candidates: list[dict] = []
        temps_min = [float(obs.temp_min_c)] if obs else []
        temps_max = [float(obs.temp_max_c)] if obs else []
        humidities = [float(obs.humidity_pct)] if obs else []
        iot_temps = [float(r.air_temp_c) for r in iot_recent if r.air_temp_c is not None]
        iot_hum = [float(r.humidity_pct) for r in iot_recent if r.humidity_pct is not None]

        min_t = min(temps_min + iot_temps) if (temps_min or iot_temps) else None
        max_t = max(temps_max + iot_temps) if (temps_max or iot_temps) else None
        max_h = max(humidities + iot_hum) if (humidities or iot_hum) else None
        src = "iot_sensor" if iot_temps and (not obs or min(iot_temps) <= float(obs.temp_min_c) or max(iot_temps) >= float(obs.temp_max_c)) else "weather_observation"

        if min_t is not None and min_t <= 3.5:
            candidates.append(
                {
                    "hazard_kind": "frost",
                    "severity": "critical" if min_t <= 1.0 else "warning",
                    "observed_value": round(min_t, 2),
                    "threshold_value": 3.5,
                    "source": src,
                    "mitigation_advice": "Run light evening micro-irrigation & smoke/mulch frost covers before dawn.",
                }
            )
        if max_t is not None and max_t >= 39.0:
            candidates.append(
                {
                    "hazard_kind": "heatwave",
                    "severity": "critical" if max_t >= 42.0 else "warning",
                    "observed_value": round(max_t, 2),
                    "threshold_value": 39.0,
                    "source": src,
                    "mitigation_advice": "Shift irrigation to night hours and pause daytime foliar chemical sprays.",
                }
            )
        if max_h is not None and max_h >= 88.0:
            candidates.append(
                {
                    "hazard_kind": "high_humidity_blight",
                    "severity": "warning",
                    "observed_value": round(max_h, 2),
                    "threshold_value": 88.0,
                    "source": src,
                    "mitigation_advice": "Inspect lower foliage for Late Blight / powdery mildew and improve airflow.",
                }
            )
        if obs and float(obs.wind_speed_kmh) >= 35.0:
            candidates.append(
                {
                    "hazard_kind": "gale_wind",
                    "severity": "warning",
                    "observed_value": round(float(obs.wind_speed_kmh), 2),
                    "threshold_value": 35.0,
                    "source": "weather_observation",
                    "mitigation_advice": "Halt drone/boom spraying immediately and brace tall trellis crops.",
                }
            )

        created: list[MicroclimateThresholdEvent] = []
        for item in candidates:
            existing = MicroclimateThresholdEvent.query.filter_by(
                farm_id=farm.id, hazard_kind=item["hazard_kind"], status="active"
            ).first()
            if existing:
                continue
            ev = MicroclimateThresholdEvent(
                farm_id=farm.id,
                detected_by_id=user.id,
                hazard_kind=item["hazard_kind"],
                severity=item["severity"],
                observed_value=item["observed_value"],
                threshold_value=item["threshold_value"],
                source=item["source"],
                mitigation_advice=item["mitigation_advice"],
                status="active",
                detected_at=utcnow(),
            )
            db.session.add(ev)
            db.session.flush()
            created.append(ev)

        AuditService.log(
            action="weather.extremes_scanned",
            entity_type="farm",
            entity_id=farm.id,
            actor=user,
            details={"new_events": len(created)},
        )
        db.session.commit()
        return {
            "farm_id": farm.id,
            "farm_name": farm.name,
            "new_events_count": len(created),
            "events": [e.to_dict() for e in created],
        }

    @staticmethod
    def list_farm_extremes(user: User, farm_id: int) -> list[dict]:
        farm = FarmRepository.get_by_id(farm_id)
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_read_access(user, farm)
        rows = (
            MicroclimateThresholdEvent.query.filter_by(farm_id=farm.id)
            .order_by(MicroclimateThresholdEvent.detected_at.desc(), MicroclimateThresholdEvent.id.desc())
            .limit(25)
            .all()
        )
        return [r.to_dict() for r in rows]

    @staticmethod
    def resolve_extreme_event(user: User, event_id: int) -> dict:
        ev = db.session.get(MicroclimateThresholdEvent, event_id)
        if not ev:
            raise ApiError("Microclimate threshold event not found.", status_code=404, code="EVENT_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, ev.farm)
        ev.status = "resolved"
        AuditService.log(
            action="weather.extreme_resolved",
            entity_type="microclimate_threshold_event",
            entity_id=ev.id,
            actor=user,
            details={"hazard_kind": ev.hazard_kind},
        )
        db.session.commit()
        return ev.to_dict()
