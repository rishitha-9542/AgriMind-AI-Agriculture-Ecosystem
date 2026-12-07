"""Repository layer for Irrigation Scheduling."""

from datetime import date

from sqlalchemy import func, or_

from agrimind.extensions import db
from agrimind.models.farm import Farm
from agrimind.models.irrigation import IrrigationSchedule, WaterConsumptionLog, WaterSourceBudget
from agrimind.repositories.scope import apply_farm_scope


class IrrigationScheduleRepository:
    @staticmethod
    def get_by_id(schedule_id: int) -> IrrigationSchedule | None:
        return db.session.get(IrrigationSchedule, schedule_id)

    @staticmethod
    def get_by_code(schedule_code: str) -> IrrigationSchedule | None:
        return IrrigationSchedule.query.filter_by(schedule_code=schedule_code).first()

    @staticmethod
    def list_accessible_query(
        user_id: int,
        permissions: set[str],
        farm_id: int | None = None,
        plot_id: int | None = None,
        status: str | None = None,
        method: str | None = None,
        search: str | None = None,
    ):
        query = apply_farm_scope(
            IrrigationSchedule.query.join(Farm, IrrigationSchedule.farm_id == Farm.id),
            IrrigationSchedule,
            user_id,
            permissions,
        )
        if farm_id is not None:
            query = query.filter(IrrigationSchedule.farm_id == farm_id)
        if plot_id is not None:
            query = query.filter(IrrigationSchedule.plot_id == plot_id)
        if status:
            query = query.filter(IrrigationSchedule.status == status.strip())
        if method:
            query = query.filter(IrrigationSchedule.irrigation_method == method.strip())
        if search:
            term = f"%{search.strip()}%"
            query = query.filter(
                or_(
                    IrrigationSchedule.schedule_code.ilike(term),
                    IrrigationSchedule.title.ilike(term),
                    IrrigationSchedule.crop_name.ilike(term),
                )
            )
        return query.order_by(IrrigationSchedule.next_run_date.asc(), IrrigationSchedule.id.desc())


class WaterConsumptionRepository:
    @staticmethod
    def get_by_id(log_id: int) -> WaterConsumptionLog | None:
        return db.session.get(WaterConsumptionLog, log_id)

    @staticmethod
    def list_accessible_query(
        user_id: int,
        permissions: set[str],
        farm_id: int | None = None,
        plot_id: int | None = None,
        water_source: str | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
    ):
        query = apply_farm_scope(
            WaterConsumptionLog.query.join(Farm, WaterConsumptionLog.farm_id == Farm.id),
            WaterConsumptionLog,
            user_id,
            permissions,
        )
        if farm_id is not None:
            query = query.filter(WaterConsumptionLog.farm_id == farm_id)
        if plot_id is not None:
            query = query.filter(WaterConsumptionLog.plot_id == plot_id)
        if water_source:
            query = query.filter(WaterConsumptionLog.water_source == water_source.strip())
        if date_from is not None:
            query = query.filter(WaterConsumptionLog.irrigated_date >= date_from)
        if date_to is not None:
            query = query.filter(WaterConsumptionLog.irrigated_date <= date_to)
        return query.order_by(WaterConsumptionLog.irrigated_date.desc(), WaterConsumptionLog.id.desc())

    @staticmethod
    def sum_liters_for_window(farm_id: int, water_source: str, start_date: date, end_date: date) -> float:
        total = (
            db.session.query(func.coalesce(func.sum(WaterConsumptionLog.volume_liters), 0))
            .filter(
                WaterConsumptionLog.farm_id == farm_id,
                WaterConsumptionLog.water_source == water_source,
                WaterConsumptionLog.irrigated_date >= start_date,
                WaterConsumptionLog.irrigated_date <= end_date,
            )
            .scalar()
        )
        return float(total or 0.0)


class WaterBudgetRepository:
    @staticmethod
    def get_by_id(budget_id: int) -> WaterSourceBudget | None:
        return db.session.get(WaterSourceBudget, budget_id)

    @staticmethod
    def list_accessible_query(user_id: int, permissions: set[str], farm_id: int | None = None):
        query = apply_farm_scope(
            WaterSourceBudget.query.join(Farm, WaterSourceBudget.farm_id == Farm.id),
            WaterSourceBudget,
            user_id,
            permissions,
        )
        if farm_id is not None:
            query = query.filter(WaterSourceBudget.farm_id == farm_id)
        return query.order_by(WaterSourceBudget.period_end.desc(), WaterSourceBudget.id.desc())
