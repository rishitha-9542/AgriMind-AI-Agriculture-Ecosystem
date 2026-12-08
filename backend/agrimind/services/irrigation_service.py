"""Business logic service for Irrigation Scheduling."""

import uuid
from datetime import date, timedelta

from agrimind.common.errors import ApiError
from agrimind.common.pagination import paginate_query
from agrimind.extensions import db
from agrimind.models.base import utcnow
from agrimind.models.iot import IotSensorReading
from agrimind.models.irrigation import (
    FertigationRecipeRun,
    IrrigationSchedule,
    PumpEnergyTelemetry,
    WaterConsumptionLog,
    WaterSourceBudget,
)
from agrimind.models.weather import WeatherObservation
from agrimind.models.user import User
from agrimind.repositories.farm_repository import FarmRepository, PlotRepository
from agrimind.repositories.irrigation_repository import (
    IrrigationScheduleRepository,
    WaterBudgetRepository,
    WaterConsumptionRepository,
)
from agrimind.services.audit_service import AuditService
from agrimind.services.farm_service import FarmService

FREQUENCY_INTERVAL_MAP = {
    "daily": 1,
    "alternate_days": 2,
    "every_3_days": 3,
    "weekly": 7,
}


def resolve_interval_days(frequency: str, explicit_interval: int | None) -> int:
    if frequency == "custom":
        if explicit_interval is None:
            raise ApiError("interval_days is required when frequency is 'custom'.", status_code=422, code="VALIDATION_ERROR")
        return explicit_interval
    return explicit_interval if explicit_interval is not None else FREQUENCY_INTERVAL_MAP.get(frequency, 3)


class IrrigationScheduleService:
    """Manages farm plot irrigation schedules and lifecycle state transitions."""

    @staticmethod
    def _ensure_write_access(user: User, farm) -> None:
        perms = set(user.permissions)
        if "farms:manage_all" in perms or "plots:manage_all" in perms:
            return
        if ("farms:manage_own" in perms or "plots:manage_own" in perms) and farm.owner_id == user.id:
            return
        if ("farms:manage_assigned" in perms or "plots:manage_assigned" in perms) and farm.assigned_officer_id == user.id:
            return
        if "plots:update_crop" in perms:
            return
        raise ApiError("You do not have permission to manage irrigation schedules on this plot.", status_code=403, code="FORBIDDEN_IRRIGATION_ACCESS")

    @classmethod
    def list_schedules(
        cls,
        user: User,
        page: int,
        per_page: int,
        farm_id: int | None = None,
        plot_id: int | None = None,
        status: str | None = None,
        method: str | None = None,
        search: str | None = None,
    ) -> dict:
        query = IrrigationScheduleRepository.list_accessible_query(
            user_id=user.id,
            permissions=set(user.permissions),
            farm_id=farm_id,
            plot_id=plot_id,
            status=status,
            method=method,
            search=search,
        )
        return paginate_query(query, lambda item: item.to_dict(), page, per_page)

    @classmethod
    def create_schedule(cls, user: User, data: dict) -> dict:
        plot = PlotRepository.get_by_id(data["plot_id"])
        if not plot:
            raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
        cls._ensure_write_access(user, plot.farm)

        end_date = data.get("end_date")
        if end_date and end_date < data["start_date"]:
            raise ApiError("end_date cannot be earlier than start_date.", status_code=422, code="VALIDATION_ERROR")

        frequency = data.get("frequency", "every_3_days")
        interval_days = resolve_interval_days(frequency, data.get("interval_days"))

        schedule_code = (data.get("schedule_code") or f"IRR-{uuid.uuid4().hex[:6].upper()}").strip().upper()
        if IrrigationScheduleRepository.get_by_code(schedule_code):
            raise ApiError("An irrigation schedule with this code already exists.", status_code=409, code="SCHEDULE_CODE_EXISTS")

        record = IrrigationSchedule(
            farm_id=plot.farm_id,
            plot_id=plot.id,
            created_by_id=user.id,
            schedule_code=schedule_code,
            title=data["title"].strip(),
            crop_name=data.get("crop_name") or plot.current_crop,
            irrigation_method=data.get("irrigation_method") or plot.irrigation_type or "Drip",
            frequency=frequency,
            interval_days=interval_days,
            start_date=data["start_date"],
            end_date=end_date,
            preferred_time=data.get("preferred_time", "06:00"),
            duration_minutes=data.get("duration_minutes", 45),
            planned_liters=data["planned_liters"],
            status="active",
            next_run_date=data["start_date"],
            notes=data.get("notes"),
        )
        db.session.add(record)
        db.session.flush()

        AuditService.log(
            action="irrigation_schedule.create",
            entity_type="irrigation_schedule",
            entity_id=record.id,
            actor=user,
            details={"schedule_code": record.schedule_code, "plot_id": plot.id},
        )
        db.session.commit()
        return record.to_dict()

    @classmethod
    def get_schedule(cls, user: User, schedule_id: int) -> dict:
        record = IrrigationScheduleRepository.get_by_id(schedule_id)
        if not record:
            raise ApiError("Irrigation schedule not found.", status_code=404, code="SCHEDULE_NOT_FOUND")
        FarmService._ensure_farm_read_access(user, record.farm)
        return record.to_dict()

    @classmethod
    def update_schedule(cls, user: User, schedule_id: int, data: dict) -> dict:
        record = IrrigationScheduleRepository.get_by_id(schedule_id)
        if not record:
            raise ApiError("Irrigation schedule not found.", status_code=404, code="SCHEDULE_NOT_FOUND")
        cls._ensure_write_access(user, record.farm)

        for field in ("title", "crop_name", "irrigation_method", "end_date", "preferred_time", "duration_minutes", "planned_liters", "notes"):
            if field in data:
                setattr(record, field, data[field])

        if "frequency" in data or "interval_days" in data:
            freq = data.get("frequency", record.frequency)
            record.frequency = freq
            record.interval_days = resolve_interval_days(freq, data.get("interval_days"))

        if record.end_date and record.end_date < record.start_date:
            raise ApiError("end_date cannot be earlier than start_date.", status_code=422, code="VALIDATION_ERROR")

        AuditService.log(
            action="irrigation_schedule.update",
            entity_type="irrigation_schedule",
            entity_id=record.id,
            actor=user,
            details={"updated_fields": sorted(data.keys())},
        )
        db.session.commit()
        return record.to_dict()

    @classmethod
    def transition_status(cls, user: User, schedule_id: int, target_status: str) -> dict:
        record = IrrigationScheduleRepository.get_by_id(schedule_id)
        if not record:
            raise ApiError("Irrigation schedule not found.", status_code=404, code="SCHEDULE_NOT_FOUND")
        cls._ensure_write_access(user, record.farm)

        record.status = target_status
        if target_status in ("completed", "cancelled"):
            record.next_run_date = None
        elif target_status == "active" and record.next_run_date is None:
            record.next_run_date = record.start_date

        AuditService.log(
            action=f"irrigation_schedule.{target_status}",
            entity_type="irrigation_schedule",
            entity_id=record.id,
            actor=user,
            details={"schedule_code": record.schedule_code, "status": target_status},
        )
        db.session.commit()
        return record.to_dict()

    @classmethod
    def mark_executed(cls, user: User, schedule_id: int) -> dict:
        record = IrrigationScheduleRepository.get_by_id(schedule_id)
        if not record:
            raise ApiError("Irrigation schedule not found.", status_code=404, code="SCHEDULE_NOT_FOUND")
        cls._ensure_write_access(user, record.farm)
        if record.status != "active":
            raise ApiError("Only active irrigation schedules can be marked executed.", status_code=400, code="SCHEDULE_NOT_ACTIVE")

        base_date = record.next_run_date or utcnow().date()
        candidate_next = base_date + timedelta(days=record.interval_days)
        record.last_run_at = utcnow()
        if record.end_date and candidate_next > record.end_date:
            record.status = "completed"
            record.next_run_date = None
        else:
            record.next_run_date = candidate_next

        AuditService.log(
            action="irrigation_schedule.execute",
            entity_type="irrigation_schedule",
            entity_id=record.id,
            actor=user,
            details={"next_run_date": record.next_run_date.isoformat() if record.next_run_date else None, "status": record.status},
        )
        db.session.commit()
        return record.to_dict()

    @classmethod
    def delete_schedule(cls, user: User, schedule_id: int) -> None:
        record = IrrigationScheduleRepository.get_by_id(schedule_id)
        if not record:
            raise ApiError("Irrigation schedule not found.", status_code=404, code="SCHEDULE_NOT_FOUND")
        perms = set(user.permissions)
        if "farms:manage_all" not in perms and not ("farms:manage_own" in perms and record.farm.owner_id == user.id):
            raise ApiError("Only the farm owner or an administrator can delete irrigation schedules.", status_code=403, code="FORBIDDEN_IRRIGATION_DELETE")

        code = record.schedule_code
        db.session.delete(record)
        AuditService.log(
            action="irrigation_schedule.delete",
            entity_type="irrigation_schedule",
            entity_id=schedule_id,
            actor=user,
            details={"schedule_code": code},
        )
        db.session.commit()

    @classmethod
    def compute_smart_adjustment(cls, user: User, plot_id: int, apply_to_schedule_id: int | None = None) -> dict:
        from agrimind.services.crop_water_service import CropWaterEngine

        plot = PlotRepository.get_by_id(plot_id)
        if not plot:
            raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
        FarmService._ensure_farm_read_access(user, plot.farm)

        latest_iot = (
            IotSensorReading.query.filter_by(plot_id=plot.id)
            .order_by(IotSensorReading.recorded_at.desc(), IotSensorReading.id.desc())
            .first()
        )
        latest_weather = (
            WeatherObservation.query.filter_by(farm_id=plot.farm_id)
            .order_by(WeatherObservation.observed_date.desc(), WeatherObservation.id.desc())
            .first()
        )

        moisture_pct = float(latest_iot.soil_moisture_pct) if (latest_iot and latest_iot.soil_moisture_pct is not None) else None
        temp_min = float(latest_weather.temp_min_c) if latest_weather else 18.0
        temp_max = (
            float(latest_weather.temp_max_c)
            if latest_weather
            else (float(latest_iot.air_temp_c) if (latest_iot and latest_iot.air_temp_c is not None) else 32.0)
        )
        if temp_max < temp_min:
            temp_min = round(temp_max - 6.0, 1)
        humidity = (
            float(latest_iot.humidity_pct)
            if (latest_iot and latest_iot.humidity_pct is not None)
            else (float(latest_weather.humidity_pct) if latest_weather else 55.0)
        )
        rainfall = (
            float(latest_weather.rainfall_mm)
            if latest_weather
            else (float(latest_iot.rainfall_mm) if (latest_iot and latest_iot.rainfall_mm is not None) else 0.0)
        )

        calc = CropWaterEngine.calculate(
            user,
            {
                "plot_id": plot.id,
                "crop_name": plot.current_crop or "wheat",
                "temp_min_c": temp_min,
                "temp_max_c": temp_max,
                "humidity_pct": humidity,
                "rainfall_mm_day": rainfall,
                "soil_moisture_pct": moisture_pct,
            },
        )

        if calc["recommended_liters_per_event"] == 0 or (moisture_pct is not None and moisture_pct >= 65.0):
            decision = "defer_wet_or_rain"
        elif moisture_pct is not None and moisture_pct < 25.0:
            decision = "boost_deficit"
        else:
            decision = "standard_et_schedule"

        schedule_updated = None
        if apply_to_schedule_id is not None:
            if "irrigation:manage" not in set(user.permissions):
                raise ApiError("Missing irrigation:manage permission.", status_code=403, code="FORBIDDEN")
            sched = IrrigationScheduleRepository.get_by_id(apply_to_schedule_id)
            if not sched or sched.plot_id != plot.id:
                raise ApiError("Schedule not found on this plot.", status_code=404, code="SCHEDULE_NOT_FOUND")
            cls._ensure_write_access(user, sched.farm)
            if calc["recommended_liters_per_event"] > 0:
                sched.planned_liters = calc["recommended_liters_per_event"]
            else:
                sched.status = "paused"
            AuditService.log(
                action="irrigation_schedule.smart_adjusted",
                entity_type="irrigation_schedule",
                entity_id=sched.id,
                actor=user,
                details={"decision": decision, "planned_liters": float(sched.planned_liters), "status": sched.status},
            )
            db.session.commit()
            schedule_updated = sched.to_dict()

        return {
            "plot_id": plot.id,
            "plot_name": plot.name,
            "decision": decision,
            "telemetry_used": {
                "iot_reading_id": latest_iot.id if latest_iot else None,
                "soil_moisture_pct": moisture_pct,
                "weather_obs_id": latest_weather.id if latest_weather else None,
                "rainfall_mm_day": rainfall,
            },
            "water_requirement": calc,
            "schedule_updated": schedule_updated,
        }


class WaterConsumptionService:
    """Tracks plot water logs, source quotas/budgets, and water efficiency metrics."""

    @classmethod
    def list_logs(
        cls,
        user: User,
        page: int,
        per_page: int,
        farm_id: int | None = None,
        plot_id: int | None = None,
        water_source: str | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> dict:
        query = WaterConsumptionRepository.list_accessible_query(
            user_id=user.id,
            permissions=set(user.permissions),
            farm_id=farm_id,
            plot_id=plot_id,
            water_source=water_source,
            date_from=date_from,
            date_to=date_to,
        )
        return paginate_query(query, lambda item: item.to_dict(), page, per_page)

    @classmethod
    def create_log(cls, user: User, data: dict) -> dict:
        plot = PlotRepository.get_by_id(data["plot_id"])
        if not plot:
            raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
        IrrigationScheduleService._ensure_write_access(user, plot.farm)

        schedule_id = data.get("schedule_id")
        if schedule_id is not None:
            schedule = IrrigationScheduleRepository.get_by_id(schedule_id)
            if not schedule:
                raise ApiError("Linked irrigation schedule not found.", status_code=404, code="SCHEDULE_NOT_FOUND")
            if schedule.plot_id != plot.id:
                raise ApiError("Linked irrigation schedule belongs to a different plot.", status_code=400, code="SCHEDULE_PLOT_MISMATCH")

        duration = data.get("duration_minutes", 45)
        flow_rate = data.get("flow_rate_lpm")
        if flow_rate is None and duration > 0:
            flow_rate = round(float(data["volume_liters"]) / duration, 2)

        record = WaterConsumptionLog(
            farm_id=plot.farm_id,
            plot_id=plot.id,
            schedule_id=schedule_id,
            logged_by_id=user.id,
            log_code=f"WTR-{uuid.uuid4().hex[:6].upper()}",
            irrigated_date=data["irrigated_date"],
            water_source=data.get("water_source", "borewell"),
            irrigation_method=data.get("irrigation_method") or plot.irrigation_type or "Drip",
            volume_liters=data["volume_liters"],
            duration_minutes=duration,
            flow_rate_lpm=flow_rate,
            moisture_before_pct=data.get("moisture_before_pct"),
            moisture_after_pct=data.get("moisture_after_pct"),
            pump_energy_kwh=data.get("pump_energy_kwh"),
            notes=data.get("notes"),
        )
        db.session.add(record)
        db.session.flush()

        AuditService.log(
            action="water_log.create",
            entity_type="water_consumption_log",
            entity_id=record.id,
            actor=user,
            details={"log_code": record.log_code, "plot_id": plot.id, "volume_liters": float(record.volume_liters)},
        )
        db.session.commit()
        return record.to_dict()

    @classmethod
    def delete_log(cls, user: User, log_id: int) -> None:
        record = WaterConsumptionRepository.get_by_id(log_id)
        if not record:
            raise ApiError("Water consumption log not found.", status_code=404, code="WATER_LOG_NOT_FOUND")
        perms = set(user.permissions)
        if "farms:manage_all" not in perms and not ("farms:manage_own" in perms and record.farm.owner_id == user.id):
            raise ApiError("Only the farm owner or an administrator can delete water logs.", status_code=403, code="FORBIDDEN_WATER_LOG_DELETE")
        code = record.log_code
        db.session.delete(record)
        AuditService.log(
            action="water_log.delete",
            entity_type="water_consumption_log",
            entity_id=log_id,
            actor=user,
            details={"log_code": code},
        )
        db.session.commit()

    @staticmethod
    def _serialize_budget(budget: WaterSourceBudget) -> dict:
        data = budget.to_dict()
        consumed = WaterConsumptionRepository.sum_liters_for_window(
            farm_id=budget.farm_id,
            water_source=budget.water_source,
            start_date=budget.period_start,
            end_date=budget.period_end,
        )
        allocated = float(budget.allocated_liters)
        utilization = round((consumed / allocated) * 100.0, 2) if allocated > 0 else 0.0
        data["consumed_liters"] = round(consumed, 2)
        data["remaining_liters"] = round(max(0.0, allocated - consumed), 2)
        data["utilization_pct"] = utilization
        data["is_alert_triggered"] = utilization >= budget.alert_threshold_pct
        return data

    @classmethod
    def list_budgets(cls, user: User, page: int, per_page: int, farm_id: int | None = None) -> dict:
        query = WaterBudgetRepository.list_accessible_query(user.id, set(user.permissions), farm_id=farm_id)
        return paginate_query(query, cls._serialize_budget, page, per_page)

    @classmethod
    def create_budget(cls, user: User, data: dict) -> dict:
        farm = FarmRepository.get_by_id(data["farm_id"])
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        IrrigationScheduleService._ensure_write_access(user, farm)
        if data["period_end"] < data["period_start"]:
            raise ApiError("period_end must be on or after period_start.", status_code=422, code="VALIDATION_ERROR")

        budget = WaterSourceBudget(
            farm_id=farm.id,
            created_by_id=user.id,
            water_source=data.get("water_source", "borewell"),
            period_type=data.get("period_type", "monthly"),
            period_start=data["period_start"],
            period_end=data["period_end"],
            allocated_liters=data["allocated_liters"],
            alert_threshold_pct=data.get("alert_threshold_pct", 80),
            notes=data.get("notes"),
        )
        db.session.add(budget)
        db.session.flush()
        AuditService.log(
            action="water_budget.create",
            entity_type="water_budget",
            entity_id=budget.id,
            actor=user,
            details={"farm_id": farm.id, "water_source": budget.water_source, "allocated_liters": float(budget.allocated_liters)},
        )
        db.session.commit()
        return cls._serialize_budget(budget)

    @classmethod
    def get_summary(cls, user: User, farm_id: int | None = None) -> dict:
        perms = set(user.permissions)
        logs = WaterConsumptionRepository.list_accessible_query(user.id, perms, farm_id=farm_id).all()
        schedules = IrrigationScheduleRepository.list_accessible_query(user.id, perms, farm_id=farm_id).all()
        budgets = WaterBudgetRepository.list_accessible_query(user.id, perms, farm_id=farm_id).all()

        total_liters = round(sum(float(x.volume_liters) for x in logs), 2)
        gains = [
            float(x.moisture_after_pct) - float(x.moisture_before_pct)
            for x in logs
            if x.moisture_before_pct is not None and x.moisture_after_pct is not None
        ]
        by_source: dict[str, float] = {}
        for x in logs:
            by_source[x.water_source] = round(by_source.get(x.water_source, 0.0) + float(x.volume_liters), 2)

        serialized_budgets = [cls._serialize_budget(b) for b in budgets]
        alerts_triggered = sum(1 for b in serialized_budgets if b["is_alert_triggered"])

        return {
            "total_logs": len(logs),
            "total_volume_liters": total_liters,
            "avg_moisture_gain_pct": round(sum(gains) / len(gains), 2) if gains else None,
            "volume_by_source": by_source,
            "active_schedules": sum(1 for s in schedules if s.status == "active"),
            "total_schedules": len(schedules),
            "budget_alerts_triggered": alerts_triggered,
        }


RATE_INR_PER_KWH = {"solar": 0.0, "grid": 7.5, "diesel": 22.0}


class PumpTelemetryService:
    """Tracks irrigation pump power, specific energy efficiency, and cavitation/dry-run alerts."""

    @staticmethod
    def record_telemetry(user: User, payload: dict) -> dict:
        farm_id = payload.get("farm_id")
        if not isinstance(farm_id, int) or farm_id < 1:
            raise ApiError("Valid farm_id is required.", status_code=400, code="INVALID_FARM")
        farm = FarmRepository.get_by_id(farm_id)
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        IrrigationScheduleService._ensure_write_access(user, farm)

        runtime = int(payload.get("runtime_minutes") or 0)
        power_kw = float(payload.get("power_kw") or 0.0)
        water_liters = float(payload.get("water_pumped_liters") or 0.0)
        if runtime < 1 or power_kw <= 0 or water_liters < 0:
            raise ApiError("Valid runtime_minutes, power_kw (>0), and water_pumped_liters (>=0) are required.", status_code=400, code="INVALID_PUMP_METRICS")

        source = str(payload.get("energy_source") or "solar").strip().lower()
        if source not in RATE_INR_PER_KWH:
            raise ApiError("energy_source must be solar, grid, or diesel.", status_code=400, code="INVALID_ENERGY_SOURCE")

        energy_kwh = round(power_kw * (runtime / 60.0), 3)
        specific_energy = round((energy_kwh / (water_liters / 1000.0)), 3) if water_liters >= 50.0 else 9.999
        cavitation = (water_liters < 100.0 and power_kw >= 2.0 and runtime >= 5) or specific_energy > 2.5
        cost_inr = round(energy_kwh * RATE_INR_PER_KWH[source], 2)

        rec = PumpEnergyTelemetry(
            farm_id=farm.id,
            plot_id=payload.get("plot_id"),
            device_id=payload.get("device_id"),
            recorded_by_id=user.id,
            pump_name=str(payload.get("pump_name") or "Main Borewell Pump").strip()[:100],
            energy_source=source,
            runtime_minutes=runtime,
            power_kw=power_kw,
            energy_kwh=energy_kwh,
            water_pumped_liters=water_liters,
            specific_energy_kwh_per_1000l=specific_energy,
            cavitation_alert=cavitation,
            energy_cost_inr=cost_inr,
            recorded_at=utcnow(),
        )
        db.session.add(rec)
        db.session.flush()
        AuditService.log(
            action="irrigation.pump_telemetry_recorded",
            entity_type="pump_energy_telemetry",
            entity_id=rec.id,
            actor=user,
            details={"energy_kwh": energy_kwh, "cavitation_alert": cavitation},
        )
        db.session.commit()
        return rec.to_dict()

    @staticmethod
    def list_telemetry(user: User, farm_id: int | None = None) -> list[dict]:
        from agrimind.services.iot_service import IotService

        query = PumpEnergyTelemetry.query
        if farm_id is not None:
            farm = FarmRepository.get_by_id(farm_id)
            if not farm:
                raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
            FarmService._ensure_farm_read_access(user, farm)
            query = query.filter(PumpEnergyTelemetry.farm_id == farm_id)
        else:
            accessible = IotService._accessible_farm_ids(user)
            if accessible is not None:
                if not accessible:
                    return []
                query = query.filter(PumpEnergyTelemetry.farm_id.in_(accessible))
        return [r.to_dict() for r in query.order_by(PumpEnergyTelemetry.recorded_at.desc(), PumpEnergyTelemetry.id.desc()).limit(50).all()]

    @staticmethod
    def get_efficiency_summary(user: User, farm_id: int | None = None) -> dict:
        rows = PumpTelemetryService.list_telemetry(user, farm_id=farm_id)
        if not rows:
            return {
                "total_runs": 0,
                "total_energy_kwh": 0.0,
                "total_water_pumped_liters": 0.0,
                "avg_specific_energy_kwh_per_1000l": 0.0,
                "solar_energy_share_pct": 0.0,
                "cavitation_alerts": 0,
                "total_energy_cost_inr": 0.0,
            }
        tot_kwh = round(sum(r["energy_kwh"] for r in rows), 2)
        tot_liters = round(sum(r["water_pumped_liters"] for r in rows), 1)
        solar_kwh = sum(r["energy_kwh"] for r in rows if r["energy_source"] == "solar")
        return {
            "total_runs": len(rows),
            "total_energy_kwh": tot_kwh,
            "total_water_pumped_liters": tot_liters,
            "avg_specific_energy_kwh_per_1000l": round(tot_kwh / (tot_liters / 1000.0), 3) if tot_liters > 0 else 0.0,
            "solar_energy_share_pct": round((solar_kwh / tot_kwh) * 100.0, 1) if tot_kwh > 0 else 0.0,
            "cavitation_alerts": sum(1 for r in rows if r["cavitation_alert"]),
            "total_energy_cost_inr": round(sum(r["energy_cost_inr"] for r in rows), 2),
        }


class FertigationService:
    """Computes EC/pH-calibrated fertilizer dosing recipes and logs injection runs."""

    @staticmethod
    def create_run(user: User, payload: dict) -> dict:
        plot_id = payload.get("plot_id")
        if not isinstance(plot_id, int) or plot_id < 1:
            raise ApiError("Valid plot_id is required.", status_code=400, code="INVALID_PLOT")
        plot = PlotRepository.get_by_id(plot_id)
        if not plot:
            raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
        IrrigationScheduleService._ensure_write_access(user, plot.farm)

        target_ec = float(payload.get("target_ec_ds_m") or 1.8)
        target_ph = float(payload.get("target_ph") or 6.2)
        tank_liters = float(payload.get("tank_volume_liters") or 500.0)
        if target_ec <= 0 or target_ec > 8.0 or target_ph < 4.0 or target_ph > 9.0 or tank_liters <= 0:
            raise ApiError("Invalid EC, pH, or tank volume.", status_code=400, code="INVALID_FERTIGATION")

        latest_iot = (
            IotSensorReading.query.filter_by(plot_id=plot.id)
            .order_by(IotSensorReading.recorded_at.desc(), IotSensorReading.id.desc())
            .first()
        )
        obs_ec = payload.get("observed_ec_ds_m")
        if obs_ec is None and latest_iot and latest_iot.soil_ec_ds_m is not None:
            obs_ec = float(latest_iot.soil_ec_ds_m)
        obs_ph = payload.get("observed_ph")
        if obs_ph is None and latest_iot and latest_iot.soil_ph is not None:
            obs_ph = float(latest_iot.soil_ph)

        concentrate_kg = round(tank_liters * target_ec * 0.00065, 2)
        if obs_ec is not None:
            diff = float(obs_ec) - target_ec
            if diff > 0.6:
                ec_status = "flush_required"
            elif abs(diff) > 0.35:
                ec_status = "adjust_dilution"
            else:
                ec_status = "optimal"
        else:
            ec_status = "optimal"

        run = FertigationRecipeRun(
            farm_id=plot.farm_id,
            plot_id=plot.id,
            fertilizer_item_id=payload.get("fertilizer_item_id"),
            created_by_id=user.id,
            recipe_name=str(payload.get("recipe_name") or "NPK 19-19-19 Drip Recipe").strip()[:120],
            crop_stage=str(payload.get("crop_stage") or "vegetative").strip()[:40],
            target_ec_ds_m=target_ec,
            target_ph=target_ph,
            observed_ec_ds_m=float(obs_ec) if obs_ec is not None else None,
            observed_ph=float(obs_ph) if obs_ph is not None else None,
            tank_volume_liters=tank_liters,
            concentrate_kg=concentrate_kg,
            dilution_ratio_str=str(payload.get("dilution_ratio_str") or "1:100")[:40],
            ec_deviation_status=ec_status,
            injected_at=utcnow(),
        )
        db.session.add(run)
        db.session.flush()
        AuditService.log(
            action="irrigation.fertigation_injected",
            entity_type="fertigation_recipe_run",
            entity_id=run.id,
            actor=user,
            details={"plot_id": plot.id, "concentrate_kg": concentrate_kg, "ec_deviation_status": ec_status},
        )
        db.session.commit()
        return run.to_dict()

    @staticmethod
    def list_runs(user: User, plot_id: int | None = None) -> list[dict]:
        from agrimind.services.iot_service import IotService

        query = FertigationRecipeRun.query
        if plot_id is not None:
            plot = PlotRepository.get_by_id(plot_id)
            if not plot:
                raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
            FarmService._ensure_farm_read_access(user, plot.farm)
            query = query.filter(FertigationRecipeRun.plot_id == plot_id)
        else:
            accessible = IotService._accessible_farm_ids(user)
            if accessible is not None:
                if not accessible:
                    return []
                query = query.filter(FertigationRecipeRun.farm_id.in_(accessible))
        return [
            r.to_dict()
            for r in query.order_by(FertigationRecipeRun.injected_at.desc(), FertigationRecipeRun.id.desc()).limit(40).all()
        ]
