"""Repository layer for Farm, FarmPlot, and PlotHistory data access."""

from sqlalchemy import func, or_
from sqlalchemy.orm import joinedload

from agrimind.extensions import db
from agrimind.models.farm import Farm, FarmPlot, PlotHistory


class FarmRepository:
    @staticmethod
    def get_by_id(farm_id: int) -> Farm | None:
        return db.session.get(Farm, farm_id)

    @staticmethod
    def get_by_code(farm_code: str) -> Farm | None:
        return Farm.query.filter_by(farm_code=farm_code).first()

    @staticmethod
    def get_by_owner_and_name(owner_id: int, name: str) -> Farm | None:
        return Farm.query.filter(
            Farm.owner_id == owner_id,
            func.lower(Farm.name) == name.strip().lower(),
        ).first()

    @staticmethod
    def list_accessible_query(
        user_id: int,
        permissions: set[str],
        search: str | None = None,
        state: str | None = None,
        district: str | None = None,
        ownership_type: str | None = None,
        is_active: bool | None = None,
    ):
        query = Farm.query.options(joinedload(Farm.owner), joinedload(Farm.assigned_officer))
        if "farms:read_all" in permissions:
            pass
        else:
            clauses = []
            if "farms:read_own" in permissions:
                clauses.append(Farm.owner_id == user_id)
            if "farms:read_assigned" in permissions:
                clauses.append(Farm.assigned_officer_id == user_id)
            if clauses:
                query = query.filter(or_(*clauses))
            else:
                query = query.filter(Farm.id == -1)

        if search:
            term = f"%{search.strip()}%"
            query = query.filter(
                or_(
                    Farm.name.ilike(term),
                    Farm.farm_code.ilike(term),
                    Farm.district.ilike(term),
                    Farm.state.ilike(term),
                )
            )
        if state:
            query = query.filter(Farm.state.ilike(f"%{state.strip()}%"))
        if district:
            query = query.filter(Farm.district.ilike(f"%{district.strip()}%"))
        if ownership_type:
            query = query.filter(Farm.ownership_type == ownership_type.strip())
        if is_active is not None:
            query = query.filter(Farm.is_active.is_(is_active))

        return query.order_by(Farm.created_at.desc(), Farm.id.desc())


class PlotRepository:
    @staticmethod
    def get_by_id(plot_id: int) -> FarmPlot | None:
        return db.session.get(FarmPlot, plot_id)

    @staticmethod
    def get_by_farm_and_code(farm_id: int, plot_code: str) -> FarmPlot | None:
        return FarmPlot.query.filter_by(farm_id=farm_id, plot_code=plot_code).first()

    @staticmethod
    def sum_farm_plot_area(farm_id: int, exclude_plot_id: int | None = None) -> float:
        query = db.session.query(func.coalesce(func.sum(FarmPlot.area_acres), 0)).filter(FarmPlot.farm_id == farm_id)
        if exclude_plot_id is not None:
            query = query.filter(FarmPlot.id != exclude_plot_id)
        total = query.scalar()
        return float(total or 0)

    @staticmethod
    def list_filtered_query(
        user_id: int,
        permissions: set[str],
        farm_id: int | None = None,
        status: str | None = None,
        soil_type: str | None = None,
        irrigation_type: str | None = None,
        search: str | None = None,
    ):
        query = FarmPlot.query.join(Farm, FarmPlot.farm_id == Farm.id)
        if "plots:read_all" in permissions:
            pass
        else:
            clauses = []
            if "plots:read_own" in permissions:
                clauses.append(Farm.owner_id == user_id)
            if "plots:read_assigned" in permissions:
                clauses.append(Farm.assigned_officer_id == user_id)
            if clauses:
                query = query.filter(or_(*clauses))
            else:
                query = query.filter(FarmPlot.id == -1)
        if farm_id is not None:
            query = query.filter(FarmPlot.farm_id == farm_id)
        if status:
            query = query.filter(FarmPlot.status == status.strip())
        if soil_type:
            query = query.filter(FarmPlot.soil_type == soil_type.strip())
        if irrigation_type:
            query = query.filter(FarmPlot.irrigation_type == irrigation_type.strip())
        if search:
            term = f"%{search.strip()}%"
            query = query.filter(
                or_(
                    FarmPlot.name.ilike(term),
                    FarmPlot.plot_code.ilike(term),
                    FarmPlot.current_crop.ilike(term),
                )
            )
        return query.order_by(FarmPlot.created_at.desc(), FarmPlot.id.desc())

    @staticmethod
    def add_history(
        plot_id: int,
        changed_by_id: int | None,
        event_type: str,
        previous_status: str | None = None,
        new_status: str | None = None,
        previous_crop: str | None = None,
        new_crop: str | None = None,
        notes: str | None = None,
    ) -> PlotHistory:
        entry = PlotHistory(
            plot_id=plot_id,
            changed_by_id=changed_by_id,
            event_type=event_type,
            previous_status=previous_status,
            new_status=new_status,
            previous_crop=previous_crop,
            new_crop=new_crop,
            notes=notes,
        )
        db.session.add(entry)
        return entry
