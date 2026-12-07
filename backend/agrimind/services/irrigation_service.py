"""Business logic service for Irrigation Scheduling."""

import uuid
from datetime import timedelta

from agrimind.common.errors import ApiError
from agrimind.common.pagination import paginate_query
from agrimind.extensions import db
from agrimind.models.base import utcnow
from agrimind.models.irrigation import IrrigationSchedule
from agrimind.models.user import User
from agrimind.repositories.farm_repository import PlotRepository
from agrimind.repositories.irrigation_repository import IrrigationScheduleRepository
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
