"""Phase 6 Agronomic Calendar Work Orders & Harvest Readiness Planner Service."""

from datetime import date, timedelta
from pathlib import Path
import sys
import uuid

from agrimind.common.constants import FIELD_TASK_PRIORITIES, FIELD_TASK_STATUSES, FIELD_TASK_TYPES
from agrimind.common.errors import ApiError
from agrimind.common.pagination import paginate_query
from agrimind.extensions import db
from agrimind.models.base import utcnow
from agrimind.models.disease_intelligence import DiseaseOutbreakAlert
from agrimind.models.farm import Farm, FarmPlot
from agrimind.models.field_operations import FieldTask, HarvestReadinessCheck
from agrimind.models.finance import FinanceTransaction
from agrimind.models.iot import IotSensorReading
from agrimind.models.soil import SoilTest
from agrimind.models.warehouse_traceability import WarehouseStorageLot
from agrimind.models.weather import WeatherObservation
from agrimind.services.audit_service import AuditService
from agrimind.services.farm_service import FarmService
from agrimind.services.iot_service import IotService

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.inference.crop_calendar_engine import (  # noqa: E402
    evaluate_harvest_readiness,
    generate_season_milestones,
)


class FieldOperationsService:
    """Manages crop activity schedules, crew work orders, and live harvest readiness scoring."""

    @staticmethod
    def list_tasks(user, filters: dict, page: int, per_page: int) -> dict:
        accessible = IotService._accessible_farm_ids(user)
        q = FieldTask.query
        if filters.get("farm_id"):
            farm = db.session.get(Farm, int(filters["farm_id"]))
            if not farm:
                raise ApiError("Farm not found.", status_code=404, code="NOT_FOUND")
            FarmService._ensure_farm_read_access(user, farm)
            q = q.filter(FieldTask.farm_id == farm.id)
        elif accessible is not None:
            q = q.filter(FieldTask.farm_id.in_(accessible)) if accessible else q.filter(False)

        if filters.get("plot_id"):
            q = q.filter(FieldTask.plot_id == int(filters["plot_id"]))
        if filters.get("status"):
            q = q.filter(FieldTask.status == str(filters["status"]).strip().lower())
        if filters.get("task_type"):
            q = q.filter(FieldTask.task_type == str(filters["task_type"]).strip().lower())

        q = q.order_by(FieldTask.due_date.asc(), FieldTask.id.asc())
        return paginate_query(q, lambda row: row.to_dict(), page, per_page)

    @staticmethod
    def create_task(user, payload: dict) -> dict:
        plot_id = payload.get("plot_id")
        if not plot_id:
            raise ApiError("plot_id is required.", status_code=400, code="VALIDATION_ERROR")
        plot = db.session.get(FarmPlot, int(plot_id))
        if not plot:
            raise ApiError("Plot not found.", status_code=404, code="NOT_FOUND")
        FarmService._ensure_farm_write_access(user, plot.farm)

        title = str(payload.get("title") or "").strip()
        if not title:
            raise ApiError("Task title is required.", status_code=400, code="VALIDATION_ERROR")
        task_type = str(payload.get("task_type") or "scouting").strip().lower()
        if task_type not in FIELD_TASK_TYPES:
            raise ApiError(f"Unsupported task_type '{task_type}'.", status_code=400, code="VALIDATION_ERROR")
        priority = str(payload.get("priority") or "normal").strip().lower()
        if priority not in FIELD_TASK_PRIORITIES:
            raise ApiError(f"Unsupported priority '{priority}'.", status_code=400, code="VALIDATION_ERROR")

        due_val = date.fromisoformat(str(payload.get("due_date") or utcnow().date().isoformat()))
        task = FieldTask(
            farm_id=plot.farm_id,
            plot_id=plot.id,
            assigned_to_id=int(payload["assigned_to_id"]) if payload.get("assigned_to_id") else user.id,
            created_by_id=user.id,
            task_code=f"TSK-{uuid.uuid4().hex[:8].upper()}",
            title=title[:160],
            crop_name=str(payload.get("crop_name") or plot.current_crop or "General Crop")[:80],
            growth_stage=str(payload.get("growth_stage") or "")[:60] or None,
            task_type=task_type,
            priority=priority,
            due_date=due_val,
            estimated_labor_hours=float(payload.get("estimated_labor_hours") or 4.0),
            crew_size=int(payload.get("crew_size") or 2),
            estimated_cost_inr=float(payload.get("estimated_cost_inr") or 560.0),
            checklist_json=list(payload.get("checklist") or []),
            status="scheduled",
            notes=str(payload.get("notes") or "")[:1000] or None,
        )
        db.session.add(task)
        db.session.flush()
        AuditService.log(
            "operations.task_created",
            "field_task",
            entity_id=str(task.id),
            actor=user,
            details={"task_code": task.task_code, "plot_id": plot.id, "task_type": task_type},
        )
        db.session.commit()
        return task.to_dict()

    @staticmethod
    def generate_crop_calendar(user, payload: dict) -> dict:
        plot_id = payload.get("plot_id")
        if not plot_id:
            raise ApiError("plot_id is required.", status_code=400, code="VALIDATION_ERROR")
        plot = db.session.get(FarmPlot, int(plot_id))
        if not plot:
            raise ApiError("Plot not found.", status_code=404, code="NOT_FOUND")
        FarmService._ensure_farm_write_access(user, plot.farm)

        crop_name = str(payload.get("crop_name") or plot.current_crop or "").strip()
        if not crop_name:
            raise ApiError("crop_name is required (none assigned on plot).", status_code=400, code="VALIDATION_ERROR")
        sowing_raw = payload.get("sowing_date") or (plot.planting_date.isoformat() if plot.planting_date else None)
        sowing_date = date.fromisoformat(str(sowing_raw or utcnow().date().isoformat()))

        milestones = generate_season_milestones(crop_name, sowing_date, float(plot.area_acres))
        created_tasks = []
        for item in milestones:
            t = FieldTask(
                farm_id=plot.farm_id,
                plot_id=plot.id,
                assigned_to_id=user.id,
                created_by_id=user.id,
                task_code=f"CAL-{uuid.uuid4().hex[:8].upper()}",
                title=item["title"][:160],
                crop_name=crop_name[:80],
                growth_stage=item["growth_stage"][:60],
                task_type=item["task_type"],
                priority=item["priority"],
                due_date=date.fromisoformat(item["due_date"]),
                estimated_labor_hours=item["estimated_labor_hours"],
                crew_size=item["crew_size"],
                estimated_cost_inr=item["estimated_cost_inr"],
                checklist_json=item["checklist"],
                status="scheduled",
                notes=f"Auto-generated crop milestone for {crop_name}.",
            )
            db.session.add(t)
            created_tasks.append(t)

        db.session.flush()
        AuditService.log(
            "operations.calendar_generated",
            "farm_plot",
            entity_id=str(plot.id),
            actor=user,
            details={"crop_name": crop_name, "tasks_created": len(created_tasks)},
        )
        db.session.commit()
        return {
            "plot_id": plot.id,
            "crop_name": crop_name,
            "sowing_date": sowing_date.isoformat(),
            "tasks_created": len(created_tasks),
            "tasks": [t.to_dict() for t in created_tasks],
        }

    @staticmethod
    def update_task_status(user, task_id: int, payload: dict) -> dict:
        task = db.session.get(FieldTask, task_id)
        if not task:
            raise ApiError("Field task not found.", status_code=404, code="NOT_FOUND")
        FarmService._ensure_farm_write_access(user, task.farm)

        new_status = str(payload.get("status") or "").strip().lower()
        if new_status not in FIELD_TASK_STATUSES:
            raise ApiError(f"Unsupported task status '{new_status}'.", status_code=400, code="VALIDATION_ERROR")

        task.status = new_status
        if payload.get("actual_labor_hours") is not None:
            task.actual_labor_hours = float(payload["actual_labor_hours"])
        if payload.get("notes"):
            task.notes = str(payload["notes"])[:1000]

        finance_tx_id = None
        if new_status == "completed":
            task.completed_at = utcnow()
            if payload.get("record_labor_expense") and float(task.estimated_cost_inr) > 0:
                tx = FinanceTransaction(
                    farm_id=task.farm_id,
                    plot_id=task.plot_id,
                    recorded_by_id=user.id,
                    ledger_code=f"FIN-OPS-{uuid.uuid4().hex[:8].upper()}",
                    entry_type="expense",
                    category="labor",
                    crop_name=task.crop_name,
                    transaction_date=utcnow().date(),
                    amount=float(payload.get("actual_cost_inr") or task.estimated_cost_inr),
                    payment_method="cash",
                    reference_no=task.task_code,
                    description=f"Field crew work order {task.task_code}: {task.title}",
                )
                db.session.add(tx)
                db.session.flush()
                finance_tx_id = tx.id

        AuditService.log(
            "operations.task_status_updated",
            "field_task",
            entity_id=str(task.id),
            actor=user,
            details={"status": new_status, "finance_tx_id": finance_tx_id},
        )
        db.session.commit()
        data = task.to_dict()
        data["finance_transaction_id"] = finance_tx_id
        return data

    @staticmethod
    def evaluate_plot_readiness(user, payload: dict) -> dict:
        plot_id = payload.get("plot_id")
        if not plot_id:
            raise ApiError("plot_id is required.", status_code=400, code="VALIDATION_ERROR")
        plot = db.session.get(FarmPlot, int(plot_id))
        if not plot:
            raise ApiError("Plot not found.", status_code=404, code="NOT_FOUND")
        FarmService._ensure_farm_write_access(user, plot.farm)

        crop_name = str(payload.get("crop_name") or plot.current_crop or "wheat").strip()
        eval_date = date.fromisoformat(str(payload.get("evaluation_date") or utcnow().date().isoformat()))
        sowing_raw = payload.get("sowing_date") or (
            plot.planting_date.isoformat() if plot.planting_date else (eval_date - timedelta(days=90)).isoformat()
        )
        sowing_date = date.fromisoformat(str(sowing_raw))

        # Gather live telemetry, weather, disease & warehouse storage context
        weather_rows = WeatherObservation.query.filter(
            WeatherObservation.farm_id == plot.farm_id,
            WeatherObservation.observed_date >= sowing_date,
            WeatherObservation.observed_date <= eval_date,
        ).all()
        obs_gdd = sum(float(w.gdd_base10) for w in weather_rows if w.record_kind == "observed")
        forecast_rain = sum(float(w.rainfall_mm) for w in weather_rows if w.record_kind == "forecast")
        if payload.get("forecast_rain_mm") is not None:
            forecast_rain = float(payload["forecast_rain_mm"])

        accum_gdd = float(payload["accumulated_gdd"]) if payload.get("accumulated_gdd") is not None else (obs_gdd if obs_gdd > 0 else None)

        soil_moisture = None
        if payload.get("soil_moisture_pct") is not None:
            soil_moisture = float(payload["soil_moisture_pct"])
        else:
            iot_latest = (
                IotSensorReading.query.filter(
                    IotSensorReading.plot_id == plot.id,
                    IotSensorReading.soil_moisture_pct.isnot(None),
                )
                .order_by(IotSensorReading.id.desc())
                .first()
            )
            if iot_latest:
                soil_moisture = float(iot_latest.soil_moisture_pct)
            else:
                st = SoilTest.query.filter_by(plot_id=plot.id).order_by(SoilTest.id.desc()).first()
                if st and st.moisture_pct is not None:
                    soil_moisture = float(st.moisture_pct)

        active_disease = DiseaseOutbreakAlert.query.filter(
            DiseaseOutbreakAlert.status == "active",
            (DiseaseOutbreakAlert.farm_id == plot.farm_id) | (DiseaseOutbreakAlert.farm_id.is_(None)),
        ).count()
        stored_kg = sum(
            float(lot.remaining_kg)
            for lot in WarehouseStorageLot.query.filter_by(farm_id=plot.farm_id, status="stored").all()
        )

        assessment = evaluate_harvest_readiness(
            crop_name,
            area_acres=float(plot.area_acres),
            sowing_date=sowing_date,
            evaluation_date=eval_date,
            accumulated_gdd=accum_gdd,
            soil_moisture_pct=soil_moisture,
            forecast_rain_mm=forecast_rain,
            active_disease_alerts=active_disease,
            stored_warehouse_kg=stored_kg,
        )

        record = HarvestReadinessCheck(
            farm_id=plot.farm_id,
            plot_id=plot.id,
            evaluated_by_id=user.id,
            crop_name=crop_name[:80],
            sowing_date=sowing_date,
            evaluation_date=eval_date,
            days_since_sowing=assessment["days_since_sowing"],
            accumulated_gdd=assessment["accumulated_gdd"],
            target_gdd=assessment["target_gdd"],
            soil_moisture_pct=soil_moisture,
            forecast_rain_mm=forecast_rain,
            readiness_score=assessment["readiness_score"],
            readiness_status=assessment["readiness_status"],
            estimated_yield_kg=assessment["estimated_yield_kg"],
            warehouse_capacity_ok=assessment["warehouse_capacity_ok"],
            recommended_action=assessment["recommended_action"],
            details_json=assessment,
        )
        db.session.add(record)
        db.session.flush()
        AuditService.log(
            "operations.harvest_readiness_evaluated",
            "harvest_readiness_check",
            entity_id=str(record.id),
            actor=user,
            details={"plot_id": plot.id, "readiness_status": assessment["readiness_status"], "score": assessment["readiness_score"]},
        )
        db.session.commit()
        return record.to_dict()

    @staticmethod
    def list_readiness_checks(user, farm_id: int | None) -> list[dict]:
        accessible = IotService._accessible_farm_ids(user)
        q = HarvestReadinessCheck.query
        if farm_id is not None:
            farm = db.session.get(Farm, farm_id)
            if not farm:
                raise ApiError("Farm not found.", status_code=404, code="NOT_FOUND")
            FarmService._ensure_farm_read_access(user, farm)
            q = q.filter(HarvestReadinessCheck.farm_id == farm_id)
        elif accessible is not None:
            q = q.filter(HarvestReadinessCheck.farm_id.in_(accessible)) if accessible else q.filter(False)
        return [r.to_dict() for r in q.order_by(HarvestReadinessCheck.evaluation_date.desc(), HarvestReadinessCheck.id.desc()).limit(50).all()]

    @staticmethod
    def operations_summary(user) -> dict:
        accessible = IotService._accessible_farm_ids(user)
        tq = FieldTask.query
        if accessible is not None:
            tq = tq.filter(FieldTask.farm_id.in_(accessible)) if accessible else tq.filter(False)
        today = utcnow().date()
        all_tasks = tq.all()
        open_tasks = [t for t in all_tasks if t.status in ("scheduled", "in_progress")]
        overdue = [t for t in open_tasks if t.due_date and t.due_date < today]
        logged_hours = round(sum(float(t.actual_labor_hours or 0) for t in all_tasks), 2)
        return {
            "total_tasks": len(all_tasks),
            "open_tasks_count": len(open_tasks),
            "overdue_tasks_count": len(overdue),
            "completed_tasks_count": sum(1 for t in all_tasks if t.status == "completed"),
            "logged_crew_hours": logged_hours,
        }
