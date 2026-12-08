"""Phase 6 IoT Field Automation & Irrigation Execution Bridge Service."""

from datetime import timedelta
import secrets

from agrimind.common.errors import ApiError
from agrimind.common.pagination import paginate_query
from agrimind.extensions import db
from agrimind.models.base import utcnow
from agrimind.models.iot import IotDevice, IotSensorReading
from agrimind.models.iot_automation import IotAutomationExecution, IotAutomationTrigger
from agrimind.models.irrigation import IrrigationSchedule, WaterConsumptionLog
from agrimind.models.user import User
from agrimind.repositories.farm_repository import FarmRepository
from agrimind.services.audit_service import AuditService
from agrimind.services.farm_service import FarmService
from agrimind.services.iot_service import IotService


def _matches_operator(observed: float, operator: str, threshold: float) -> bool:
    if operator == "lt":
        return observed < threshold
    if operator == "lte":
        return observed <= threshold
    if operator == "gt":
        return observed > threshold
    if operator == "gte":
        return observed >= threshold
    return False


class IotAutomationService:
    @staticmethod
    def list_triggers(user: User, farm_id: int | None = None) -> list[dict]:
        query = IotAutomationTrigger.query.order_by(IotAutomationTrigger.created_at.desc())
        if farm_id is not None:
            farm = FarmRepository.get_by_id(farm_id)
            if not farm:
                raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
            FarmService._ensure_farm_read_access(user, farm)
            query = query.filter(IotAutomationTrigger.farm_id == farm_id)
        else:
            farm_ids = IotService._accessible_farm_ids(user)
            if farm_ids is not None:
                if not farm_ids:
                    return []
                query = query.filter(IotAutomationTrigger.farm_id.in_(farm_ids))
        return [item.to_dict() for item in query.all()]

    @staticmethod
    def create_trigger(user: User, payload: dict) -> dict:
        farm, plot = IotService._validate_farm_and_plot(
            user, payload["farm_id"], payload.get("plot_id"), write=True
        )
        device_id = payload.get("device_id")
        if device_id is not None:
            dev = db.session.get(IotDevice, device_id)
            if not dev or dev.farm_id != farm.id:
                raise ApiError("Device does not belong to selected farm.", status_code=400, code="INVALID_DEVICE")

        schedule_id = payload.get("irrigation_schedule_id")
        if schedule_id is not None:
            sched = db.session.get(IrrigationSchedule, schedule_id)
            if not sched or sched.farm_id != farm.id:
                raise ApiError(
                    "Irrigation schedule does not belong to selected farm.",
                    status_code=400,
                    code="INVALID_SCHEDULE",
                )
            if plot and sched.plot_id != plot.id:
                raise ApiError(
                    "Irrigation schedule does not belong to selected plot.",
                    status_code=400,
                    code="INVALID_SCHEDULE",
                )

        trigger = IotAutomationTrigger(
            farm_id=farm.id,
            plot_id=plot.id if plot else None,
            device_id=device_id,
            irrigation_schedule_id=schedule_id,
            created_by_id=user.id,
            name=payload["name"].strip(),
            trigger_metric=payload["trigger_metric"],
            operator=payload.get("operator", "lt"),
            threshold_value=payload["threshold_value"],
            action_type=payload["action_type"],
            water_source=payload.get("water_source", "drip_tank"),
            action_duration_minutes=payload.get("action_duration_minutes", 30),
            action_volume_liters=payload.get("action_volume_liters", 500.0),
            cooldown_minutes=payload.get("cooldown_minutes", 120),
            is_active=True,
        )
        db.session.add(trigger)
        db.session.flush()
        AuditService.log(
            action="iot.automation_created",
            entity_type="iot_automation_trigger",
            entity_id=trigger.id,
            actor=user,
            details={"name": trigger.name, "action_type": trigger.action_type},
        )
        db.session.commit()
        return trigger.to_dict()

    @staticmethod
    def update_trigger(user: User, trigger_id: int, payload: dict) -> dict:
        trigger = db.session.get(IotAutomationTrigger, trigger_id)
        if not trigger:
            raise ApiError("Automation trigger not found.", status_code=404, code="TRIGGER_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, trigger.farm)

        for field in (
            "is_active",
            "threshold_value",
            "action_duration_minutes",
            "action_volume_liters",
            "cooldown_minutes",
        ):
            if field in payload:
                setattr(trigger, field, payload[field])
        AuditService.log(
            action="iot.automation_updated",
            entity_type="iot_automation_trigger",
            entity_id=trigger.id,
            actor=user,
            details={"fields": sorted(payload.keys())},
        )
        db.session.commit()
        return trigger.to_dict()

    @staticmethod
    def _dispatch_trigger(
        trigger: IotAutomationTrigger,
        device: IotDevice,
        reading: IotSensorReading,
        observed_value: float,
        dry_run: bool = False,
    ) -> IotAutomationExecution:
        now = utcnow()
        threshold = float(trigger.threshold_value)
        in_cooldown = (
            not dry_run
            and trigger.last_executed_at is not None
            and (now - trigger.last_executed_at) < timedelta(minutes=trigger.cooldown_minutes)
        )

        water_log_id = None
        dispatched_liters = 0.0

        if dry_run:
            status = "dry_run"
            if trigger.action_type == "auto_irrigate":
                dispatched_liters = float(trigger.action_volume_liters or 0.0)
            summary = (
                f"Dry-run simulated {trigger.action_type} ({trigger.trigger_metric}={observed_value} "
                f"{trigger.operator} {threshold})."
            )
        elif in_cooldown:
            status = "skipped_cooldown"
            summary = (
                f"Trigger matched ({observed_value}) but skipped during {trigger.cooldown_minutes}m cooldown."
            )
        else:
            status = "executed"
            trigger.last_executed_at = now
            trigger.execution_count = (trigger.execution_count or 0) + 1
            if trigger.action_type == "auto_irrigate":
                target_plot_id = trigger.plot_id or device.plot_id
                dispatched_liters = float(trigger.action_volume_liters or 500.0)
                if target_plot_id is not None:
                    flow_lpm = (
                        round(dispatched_liters / trigger.action_duration_minutes, 2)
                        if trigger.action_duration_minutes > 0
                        else None
                    )
                    water_log = WaterConsumptionLog(
                        farm_id=trigger.farm_id,
                        plot_id=target_plot_id,
                        schedule_id=trigger.irrigation_schedule_id,
                        logged_by_id=trigger.created_by_id,
                        log_code=f"IOT-{secrets.token_hex(4).upper()}",
                        irrigated_date=now.date(),
                        water_source=trigger.water_source,
                        irrigation_method=trigger.plot.irrigation_type if trigger.plot else "Drip",
                        volume_liters=dispatched_liters,
                        duration_minutes=trigger.action_duration_minutes,
                        flow_rate_lpm=flow_lpm,
                        moisture_before_pct=(
                            observed_value if trigger.trigger_metric == "soil_moisture_pct" else None
                        ),
                        notes=f"Auto-triggered by IoT rule '{trigger.name}' on {device.device_uid}",
                    )
                    db.session.add(water_log)
                    db.session.flush()
                    water_log_id = water_log.id
                summary = (
                    f"Executed auto_irrigate ({dispatched_liters:.0f} L / {trigger.action_duration_minutes}m) "
                    f"for {device.device_uid}."
                )
            else:
                summary = (
                    f"Executed {trigger.action_type} on {device.device_uid} "
                    f"({trigger.trigger_metric}={observed_value})."
                )

        execution = IotAutomationExecution(
            trigger_id=trigger.id,
            farm_id=trigger.farm_id,
            plot_id=trigger.plot_id or device.plot_id,
            device_id=device.id,
            reading_id=reading.id,
            water_log_id=water_log_id,
            action_type=trigger.action_type,
            status=status,
            observed_value=observed_value,
            water_dispatched_liters=dispatched_liters,
            summary=summary[:300],
            executed_at=now,
        )
        db.session.add(execution)
        return execution

    @staticmethod
    def evaluate_triggers_for_reading(device: IotDevice, reading: IotSensorReading) -> list[dict]:
        triggers = IotAutomationTrigger.query.filter(
            IotAutomationTrigger.farm_id == device.farm_id,
            IotAutomationTrigger.is_active.is_(True),
            db.or_(IotAutomationTrigger.device_id == device.id, IotAutomationTrigger.device_id.is_(None)),
        ).all()

        results: list[dict] = []
        for trigger in triggers:
            if trigger.plot_id is not None and trigger.plot_id != device.plot_id:
                continue
            raw_val = getattr(reading, trigger.trigger_metric, None)
            if raw_val is None:
                continue
            val = float(raw_val)
            if _matches_operator(val, trigger.operator, float(trigger.threshold_value)):
                execution = IotAutomationService._dispatch_trigger(trigger, device, reading, val, dry_run=False)
                results.append(execution)

        if results:
            db.session.commit()
        return [item.to_dict() for item in results]

    @staticmethod
    def simulate_trigger(user: User, trigger_id: int) -> dict:
        trigger = db.session.get(IotAutomationTrigger, trigger_id)
        if not trigger:
            raise ApiError("Automation trigger not found.", status_code=404, code="TRIGGER_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, trigger.farm)

        q = IotSensorReading.query.filter_by(farm_id=trigger.farm_id)
        if trigger.device_id:
            q = q.filter(IotSensorReading.device_id == trigger.device_id)
        elif trigger.plot_id:
            q = q.filter(IotSensorReading.plot_id == trigger.plot_id)
        reading = q.order_by(IotSensorReading.recorded_at.desc()).first()
        if not reading:
            raise ApiError("No telemetry readings available to simulate this trigger.", status_code=400, code="NO_TELEMETRY")

        raw_val = getattr(reading, trigger.trigger_metric, None)
        if raw_val is None:
            raise ApiError(
                f"Latest telemetry lacks metric '{trigger.trigger_metric}'.",
                status_code=400,
                code="MISSING_METRIC",
            )
        val = float(raw_val)
        would_fire = _matches_operator(val, trigger.operator, float(trigger.threshold_value))
        execution = None
        if would_fire:
            exec_row = IotAutomationService._dispatch_trigger(
                trigger, reading.device, reading, val, dry_run=True
            )
            db.session.commit()
            execution = exec_row.to_dict()

        return {
            "trigger_id": trigger.id,
            "would_fire": would_fire,
            "observed_value": val,
            "threshold_value": float(trigger.threshold_value),
            "reading_id": reading.id,
            "simulation_execution": execution,
        }

    @staticmethod
    def list_executions(user: User, page: int, per_page: int, farm_id: int | None = None) -> dict:
        query = IotAutomationExecution.query.order_by(
            IotAutomationExecution.executed_at.desc(), IotAutomationExecution.id.desc()
        )
        if farm_id is not None:
            farm = FarmRepository.get_by_id(farm_id)
            if not farm:
                raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
            FarmService._ensure_farm_read_access(user, farm)
            query = query.filter(IotAutomationExecution.farm_id == farm_id)
        else:
            farm_ids = IotService._accessible_farm_ids(user)
            if farm_ids is not None:
                if not farm_ids:
                    return {
                        "items": [],
                        "pagination": {"page": page, "per_page": per_page, "total": 0, "pages": 0},
                    }
                query = query.filter(IotAutomationExecution.farm_id.in_(farm_ids))
        return paginate_query(query, lambda item: item.to_dict(), page, per_page)

    @staticmethod
    def get_summary(user: User, farm_id: int | None = None) -> dict:
        triggers = IotAutomationService.list_triggers(user, farm_id=farm_id)
        exec_page = IotAutomationService.list_executions(user, page=1, per_page=200, farm_id=farm_id)
        items = exec_page["items"]
        executed = [i for i in items if i["status"] == "executed"]
        skipped = [i for i in items if i["status"] == "skipped_cooldown"]
        total_water = round(sum(float(i["water_dispatched_liters"] or 0) for i in executed), 2)
        return {
            "active_triggers": sum(1 for t in triggers if t["is_active"]),
            "total_triggers": len(triggers),
            "executed_actions": len(executed),
            "cooldown_skips": len(skipped),
            "automated_water_liters": total_water,
        }
