"""Repository layer for Irrigation Scheduling."""

from sqlalchemy import or_

from agrimind.extensions import db
from agrimind.models.farm import Farm
from agrimind.models.irrigation import IrrigationSchedule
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
