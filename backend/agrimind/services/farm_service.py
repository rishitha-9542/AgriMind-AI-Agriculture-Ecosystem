"""Farm, Plot, PlotHistory, and Dashboard Summary business logic service."""

import uuid
from sqlalchemy import func

from agrimind.common.errors import ApiError
from agrimind.common.pagination import paginate_query
from agrimind.extensions import db
from agrimind.models.farm import Farm, FarmPlot
from agrimind.models.user import AuditLog, Role, User
from agrimind.repositories.farm_repository import FarmRepository, PlotRepository
from agrimind.repositories.user_repository import UserRepository
from agrimind.services.audit_service import AuditService


class FarmService:
    @staticmethod
    def _ensure_farm_read_access(user: User, farm: Farm) -> None:
        perms = set(user.permissions)
        if "farms:read_all" in perms:
            return
        if "farms:read_own" in perms and farm.owner_id == user.id:
            return
        if "farms:read_assigned" in perms and farm.assigned_officer_id == user.id:
            return
        raise ApiError("You do not have permission to view this farm.", status_code=403, code="FORBIDDEN_FARM_ACCESS")

    @staticmethod
    def _ensure_farm_write_access(user: User, farm: Farm) -> None:
        perms = set(user.permissions)
        if "farms:manage_all" in perms:
            return
        if "farms:manage_own" in perms and farm.owner_id == user.id:
            return
        if "farms:manage_assigned" in perms and farm.assigned_officer_id == user.id:
            return
        raise ApiError("You do not have permission to modify this farm.", status_code=403, code="FORBIDDEN_FARM_ACCESS")

    @staticmethod
    def _ensure_plot_read_access(user: User, farm: Farm) -> None:
        perms = set(user.permissions)
        if "plots:read_all" in perms:
            return
        if "plots:read_own" in perms and farm.owner_id == user.id:
            return
        if "plots:read_assigned" in perms and farm.assigned_officer_id == user.id:
            return
        raise ApiError("You do not have permission to view plots on this farm.", status_code=403, code="FORBIDDEN_PLOT_ACCESS")

    @staticmethod
    def _ensure_plot_write_access(user: User, farm: Farm, payload_keys: set[str] | None = None) -> None:
        perms = set(user.permissions)
        if "plots:manage_all" in perms:
            return
        if "plots:manage_own" in perms and farm.owner_id == user.id:
            return
        if "plots:manage_assigned" in perms and farm.assigned_officer_id == user.id:
            return
        if "plots:update_crop" in perms and payload_keys is not None:
            agronomist_allowed = {
                "current_crop",
                "crop_variety",
                "planting_date",
                "expected_harvest_date",
                "status",
                "notes",
                "change_notes",
            }
            if payload_keys.issubset(agronomist_allowed):
                return
        raise ApiError("You do not have permission to modify plots on this farm.", status_code=403, code="FORBIDDEN_PLOT_ACCESS")

    @staticmethod
    def list_field_officers() -> list[dict]:
        officers = (
            User.query.join(Role, User.role_id == Role.id)
            .filter(Role.name == "field_officer", User.is_active.is_(True))
            .order_by(User.full_name.asc())
            .all()
        )
        return [{"id": u.id, "full_name": u.full_name, "email": u.email} for u in officers]

    @staticmethod
    def _generate_farm_code() -> str:
        return f"FRM-{uuid.uuid4().hex[:6].upper()}"

    @staticmethod
    def _generate_plot_code(farm_id: int) -> str:
        count = FarmPlot.query.filter_by(farm_id=farm_id).count() + 1
        candidate = f"PLT-{count:02d}"
        while PlotRepository.get_by_farm_and_code(farm_id, candidate):
            count += 1
            candidate = f"PLT-{count:02d}"
        return candidate

    @classmethod
    def list_farms(
        cls,
        user: User,
        page: int,
        per_page: int,
        search: str | None = None,
        state: str | None = None,
        district: str | None = None,
        ownership_type: str | None = None,
        is_active: bool | None = None,
        assigned_to_me: bool = False,
    ) -> dict:
        query = FarmRepository.list_accessible_query(
            user_id=user.id,
            permissions=set(user.permissions),
            search=search,
            state=state,
            district=district,
            ownership_type=ownership_type,
            is_active=is_active,
        )
        if assigned_to_me:
            query = query.filter(Farm.assigned_officer_id == user.id)
        return paginate_query(query, lambda item: item.to_dict(), page, per_page)

    @classmethod
    def create_farm(cls, user: User, data: dict) -> dict:
        perms = set(user.permissions)
        if "farms:manage_all" not in perms and "farms:manage_own" not in perms:
            raise ApiError("Missing required permissions to register farms.", status_code=403, code="FORBIDDEN_PERMISSION")

        owner_id = user.id
        if data.get("owner_id") and data["owner_id"] != user.id:
            if "farms:manage_all" not in perms:
                raise ApiError("Only users with farms:manage_all can register farms for another owner.", status_code=403, code="FORBIDDEN_PERMISSION")
            owner = UserRepository.get_by_id(data["owner_id"])
            if not owner:
                raise ApiError("Specified farm owner not found.", status_code=404, code="OWNER_NOT_FOUND")
            owner_id = owner.id

        if FarmRepository.get_by_owner_and_name(owner_id, data["name"]):
            raise ApiError("A farm with this name already exists for this owner.", status_code=409, code="FARM_NAME_EXISTS")

        farm_code = (data.get("farm_code") or cls._generate_farm_code()).strip().upper()
        if FarmRepository.get_by_code(farm_code):
            raise ApiError("Farm code already exists.", status_code=409, code="FARM_CODE_EXISTS")

        assigned_officer_id = None
        if data.get("assigned_officer_id") is not None:
            if "farms:manage_all" not in perms:
                raise ApiError("Missing permission to assign field officers.", status_code=403, code="FORBIDDEN_ASSIGNMENT")
            officer = UserRepository.get_by_id(data["assigned_officer_id"])
            if not officer or officer.role != "field_officer":
                raise ApiError("Assigned officer must be a valid Field Officer user.", status_code=400, code="INVALID_OFFICER")
            assigned_officer_id = officer.id

        farm = Farm(
            owner_id=owner_id,
            assigned_officer_id=assigned_officer_id,
            name=data["name"].strip(),
            farm_code=farm_code,
            description=data.get("description"),
            location_address=data.get("location_address"),
            village_or_city=data.get("village_or_city"),
            district=data["district"].strip(),
            state=data["state"].strip(),
            country=data.get("country", "India").strip(),
            latitude=data.get("latitude"),
            longitude=data.get("longitude"),
            total_area_acres=data["total_area_acres"],
            primary_water_source=data.get("primary_water_source"),
            ownership_type=data.get("ownership_type", "owned"),
        )
        db.session.add(farm)
        db.session.flush()

        AuditService.log(
            action="farm.create",
            entity_type="farm",
            entity_id=farm.id,
            actor=user,
            details={"farm_code": farm.farm_code, "name": farm.name, "owner_id": owner_id},
        )
        db.session.commit()
        return farm.to_dict()

    @classmethod
    def get_farm(cls, user: User, farm_id: int, include_plots: bool = True) -> dict:
        farm = FarmRepository.get_by_id(farm_id)
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        cls._ensure_farm_read_access(user, farm)
        return farm.to_dict(include_plots=include_plots)

    @classmethod
    def update_farm(cls, user: User, farm_id: int, data: dict) -> dict:
        farm = FarmRepository.get_by_id(farm_id)
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        cls._ensure_farm_write_access(user, farm)

        if "name" in data and data["name"].strip().lower() != farm.name.lower():
            if FarmRepository.get_by_owner_and_name(farm.owner_id, data["name"]):
                raise ApiError("A farm with this name already exists for this owner.", status_code=409, code="FARM_NAME_EXISTS")
            farm.name = data["name"].strip()

        if "total_area_acres" in data:
            allocated_area = PlotRepository.sum_farm_plot_area(farm.id)
            if float(data["total_area_acres"]) < allocated_area:
                raise ApiError(
                    f"Total farm area ({data['total_area_acres']} acres) cannot be less than allocated plot area ({allocated_area:.2f} acres).",
                    status_code=400,
                    code="AREA_BELOW_ALLOCATED_PLOTS",
                )
            farm.total_area_acres = data["total_area_acres"]

        if "assigned_officer_id" in data:
            if "farms:manage_all" not in set(user.permissions):
                raise ApiError("Only users with farms:manage_all can assign field officers.", status_code=403, code="FORBIDDEN_ASSIGNMENT")
            officer_id = data["assigned_officer_id"]
            if officer_id is not None:
                officer = UserRepository.get_by_id(officer_id)
                if not officer or officer.role != "field_officer":
                    raise ApiError("Assigned officer must be a valid Field Officer user.", status_code=400, code="INVALID_OFFICER")
            previous_officer_id = farm.assigned_officer_id
            farm.assigned_officer_id = officer_id
            if previous_officer_id != officer_id:
                AuditService.log(
                    action="farm.assign_officer",
                    entity_type="farm",
                    entity_id=farm.id,
                    actor=user,
                    details={"previous_officer_id": previous_officer_id, "new_officer_id": officer_id},
                )

        for field in (
            "description",
            "location_address",
            "village_or_city",
            "district",
            "state",
            "country",
            "latitude",
            "longitude",
            "primary_water_source",
            "ownership_type",
            "is_active",
        ):
            if field in data:
                setattr(farm, field, data[field])

        AuditService.log(
            action="farm.update",
            entity_type="farm",
            entity_id=farm.id,
            actor=user,
            details={"updated_fields": sorted(data.keys())},
        )
        db.session.commit()
        return farm.to_dict(include_plots=True)

    @classmethod
    def list_plots(
        cls,
        user: User,
        page: int,
        per_page: int,
        farm_id: int | None = None,
        status: str | None = None,
        soil_type: str | None = None,
        irrigation_type: str | None = None,
        search: str | None = None,
    ) -> dict:
        if farm_id is not None:
            farm = FarmRepository.get_by_id(farm_id)
            if not farm:
                raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
            cls._ensure_plot_read_access(user, farm)

        query = PlotRepository.list_filtered_query(
            user_id=user.id,
            permissions=set(user.permissions),
            farm_id=farm_id,
            status=status,
            soil_type=soil_type,
            irrigation_type=irrigation_type,
            search=search,
        )
        return paginate_query(query, lambda item: item.to_dict(), page, per_page)

    @classmethod
    def create_plot(cls, user: User, farm_id: int, data: dict) -> dict:
        farm = FarmRepository.get_by_id(farm_id)
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        cls._ensure_plot_write_access(user, farm)

        allocated = PlotRepository.sum_farm_plot_area(farm.id)
        if allocated + float(data["area_acres"]) > float(farm.total_area_acres) + 1e-6:
            raise ApiError(
                f"Plot area exceeds available farm capacity. Available: {float(farm.total_area_acres) - allocated:.2f} acres.",
                status_code=400,
                code="FARM_CAPACITY_EXCEEDED",
            )

        plot_code = (data.get("plot_code") or cls._generate_plot_code(farm.id)).strip().upper()
        if PlotRepository.get_by_farm_and_code(farm.id, plot_code):
            raise ApiError("A plot with this code already exists in this farm.", status_code=409, code="PLOT_CODE_EXISTS")

        plot = FarmPlot(
            farm_id=farm.id,
            plot_code=plot_code,
            name=data["name"].strip(),
            length_meters=data.get("length_meters"),
            width_meters=data.get("width_meters"),
            area_acres=data["area_acres"],
            soil_type=data["soil_type"],
            irrigation_type=data["irrigation_type"],
            current_crop=data.get("current_crop"),
            crop_variety=data.get("crop_variety"),
            planting_date=data.get("planting_date"),
            expected_harvest_date=data.get("expected_harvest_date"),
            status=data.get("status", "active"),
            notes=data.get("notes"),
        )
        db.session.add(plot)
        db.session.flush()

        PlotRepository.add_history(
            plot_id=plot.id,
            changed_by_id=user.id,
            event_type="created",
            new_status=plot.status,
            new_crop=plot.current_crop,
            notes=data.get("notes") or "Plot initialized",
        )
        AuditService.log(
            action="plot.create",
            entity_type="farm_plot",
            entity_id=plot.id,
            actor=user,
            details={"farm_id": farm.id, "plot_code": plot.plot_code, "area_acres": float(plot.area_acres)},
        )
        db.session.commit()
        return plot.to_dict(include_history=True)

    @classmethod
    def get_plot(cls, user: User, plot_id: int) -> dict:
        plot = PlotRepository.get_by_id(plot_id)
        if not plot:
            raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
        cls._ensure_plot_read_access(user, plot.farm)
        return plot.to_dict(include_history=True)

    @classmethod
    def update_plot(cls, user: User, plot_id: int, data: dict) -> dict:
        plot = PlotRepository.get_by_id(plot_id)
        if not plot:
            raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")

        cls._ensure_plot_write_access(user, plot.farm, payload_keys=set(data.keys()))

        if "area_acres" in data:
            other_area = PlotRepository.sum_farm_plot_area(plot.farm_id, exclude_plot_id=plot.id)
            if other_area + float(data["area_acres"]) > float(plot.farm.total_area_acres) + 1e-6:
                raise ApiError(
                    "Updated plot area exceeds remaining farm area.",
                    status_code=400,
                    code="FARM_CAPACITY_EXCEEDED",
                )

        prev_status = plot.status
        prev_crop = plot.current_crop

        for field in (
            "name",
            "length_meters",
            "width_meters",
            "area_acres",
            "soil_type",
            "irrigation_type",
            "current_crop",
            "crop_variety",
            "planting_date",
            "expected_harvest_date",
            "status",
            "notes",
        ):
            if field in data:
                setattr(plot, field, data[field])

        status_changed = plot.status != prev_status
        crop_changed = plot.current_crop != prev_crop
        if status_changed or crop_changed or data.get("change_notes"):
            event_type = "status_change" if status_changed else ("crop_update" if crop_changed else "details_update")
            PlotRepository.add_history(
                plot_id=plot.id,
                changed_by_id=user.id,
                event_type=event_type,
                previous_status=prev_status,
                new_status=plot.status,
                previous_crop=prev_crop,
                new_crop=plot.current_crop,
                notes=data.get("change_notes"),
            )

        AuditService.log(
            action="plot.update",
            entity_type="farm_plot",
            entity_id=plot.id,
            actor=user,
            details={"updated_fields": sorted(data.keys())},
        )
        db.session.commit()
        return plot.to_dict(include_history=True)

    @classmethod
    def delete_plot(cls, user: User, plot_id: int) -> None:
        plot = PlotRepository.get_by_id(plot_id)
        if not plot:
            raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
        perms = set(user.permissions)
        can_delete = "plots:manage_all" in perms or ("plots:manage_own" in perms and plot.farm.owner_id == user.id)
        if not can_delete:
            raise ApiError("You do not have permission to delete this plot.", status_code=403, code="FORBIDDEN_PLOT_DELETE")

        farm_id = plot.farm_id
        plot_code = plot.plot_code
        db.session.delete(plot)
        AuditService.log(
            action="plot.delete",
            entity_type="farm_plot",
            entity_id=plot_id,
            actor=user,
            details={"farm_id": farm_id, "plot_code": plot_code},
        )
        db.session.commit()

    @staticmethod
    def get_dashboard_summary(user: User) -> dict:
        perms = set(user.permissions)
        farm_query = FarmRepository.list_accessible_query(user_id=user.id, permissions=perms)
        plot_query = PlotRepository.list_filtered_query(user_id=user.id, permissions=perms)

        total_farms = farm_query.count()
        active_farms = farm_query.filter(Farm.is_active.is_(True)).count()
        total_acreage = float(
            farm_query.with_entities(func.coalesce(func.sum(Farm.total_area_acres), 0)).scalar() or 0
        )

        total_plots = plot_query.count()
        active_plots = plot_query.filter(FarmPlot.status == "active").count()
        plots_by_status = {
            status: plot_query.filter(FarmPlot.status == status).count()
            for status in ("active", "preparing", "fallow", "harvested")
        }

        recent_farms = [f.to_dict() for f in farm_query.limit(5).all()]
        recent_activity = [
            log.to_dict()
            for log in AuditLog.query.filter(AuditLog.actor_user_id == user.id)
            .order_by(AuditLog.created_at.desc())
            .limit(8)
            .all()
        ]

        summary = {
            "role": user.role,
            "stats": {
                "total_farms": total_farms,
                "active_farms": active_farms,
                "total_acreage": round(total_acreage, 2),
                "total_plots": total_plots,
                "active_plots": active_plots,
            },
            "plots_by_status": plots_by_status,
            "recent_farms": recent_farms,
            "recent_activity": recent_activity,
        }

        if "users:read" in perms or user.role == "admin":
            role_counts = {
                role_name: User.query.join(Role, User.role_id == Role.id).filter(Role.name == role_name).count()
                for role_name in ("admin", "farmer", "agronomist", "field_officer")
            }
            summary["admin_stats"] = {
                "total_users": User.query.count(),
                "active_users": User.query.filter(User.is_active.is_(True)).count(),
                "audit_events_total": AuditLog.query.count(),
                "users_by_role": role_counts,
            }
        elif "farms:read_assigned" in perms or user.role == "field_officer":
            summary["stats"]["assigned_farms"] = Farm.query.filter(Farm.assigned_officer_id == user.id).count()

        from agrimind.models.inventory import PurchaseOrder, SeedInventoryItem, FertilizerInventoryItem
        from agrimind.models.irrigation import IrrigationSchedule, WaterConsumptionLog
        from agrimind.models.soil import SoilTest
        from agrimind.repositories.scope import apply_farm_scope

        soil_count = apply_farm_scope(
            SoilTest.query.join(Farm, SoilTest.farm_id == Farm.id), SoilTest, user.id, perms
        ).count()
        active_sched_count = (
            apply_farm_scope(
                IrrigationSchedule.query.join(Farm, IrrigationSchedule.farm_id == Farm.id),
                IrrigationSchedule,
                user.id,
                perms,
            )
            .filter(IrrigationSchedule.status == "active")
            .count()
        )
        water_liters = float(
            apply_farm_scope(
                WaterConsumptionLog.query.join(Farm, WaterConsumptionLog.farm_id == Farm.id),
                WaterConsumptionLog,
                user.id,
                perms,
            )
            .with_entities(func.coalesce(func.sum(WaterConsumptionLog.volume_liters), 0))
            .scalar()
            or 0
        )
        seeds = apply_farm_scope(
            SeedInventoryItem.query.join(Farm, SeedInventoryItem.farm_id == Farm.id), SeedInventoryItem, user.id, perms
        ).all()
        ferts = apply_farm_scope(
            FertilizerInventoryItem.query.join(Farm, FertilizerInventoryItem.farm_id == Farm.id),
            FertilizerInventoryItem,
            user.id,
            perms,
        ).all()
        inv_value = round(sum(float(i.quantity_on_hand) * float(i.unit_cost) for i in seeds + ferts), 2)
        inv_alerts = sum(1 for i in seeds + ferts if i.stock_status in ("low_stock", "out_of_stock", "expired"))
        open_pos = (
            apply_farm_scope(
                PurchaseOrder.query.join(Farm, PurchaseOrder.farm_id == Farm.id), PurchaseOrder, user.id, perms
            )
            .filter(PurchaseOrder.status.in_(("draft", "ordered")))
            .count()
        )

        summary["phase3_kpis"] = {
            "soil_tests_total": soil_count,
            "active_irrigation_schedules": active_sched_count,
            "water_liters_logged": round(water_liters, 2),
            "inventory_total_value": inv_value,
            "inventory_alerts_count": inv_alerts,
            "open_purchase_orders": open_pos,
        }

        from agrimind.services.analytics_service import AnalyticsService

        overview = AnalyticsService.get_overview(user)
        summary["phase4_kpis"] = {
            "equipment_rental_revenue": overview["equipment"]["rental_revenue_settled"],
            "marketplace_orders": overview["marketplace"]["orders_count"],
            "marketplace_gross_sales": overview["marketplace"]["gross_sales"],
            "finance_net_profit": overview["finance"]["net_profit"],
            "subsidies_disbursed": overview["schemes"]["disbursed_subsidies_amount"],
            "consultations_resolved": overview["community_and_advisory"]["consultations_resolved"],
            "community_posts": overview["community_and_advisory"]["community_posts"],
            "shipments_total": overview["logistics"]["shipments_total"],
            "on_time_delivery_pct": overview["logistics"]["on_time_rate_pct"],
        }

        from agrimind.services.executive_pulse_service import ExecutivePulseService

        summary["phase6_kpis"] = ExecutivePulseService.compute_phase6_kpis(user)

        return summary
