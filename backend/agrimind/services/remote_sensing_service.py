"""Phase 8 Satellite & Drone Remote Sensing Service."""

from __future__ import annotations

import math
import uuid

from ml.inference.spectral_ndvi_analyzer import analyze_band_grid, analyze_phenology_series

from agrimind.common.errors import ApiError
from agrimind.common.pagination import paginate_query
from agrimind.extensions import db
from agrimind.models.base import utcnow
from agrimind.models.remote_sensing import DroneFlightPlan, PlotVegetationIndex, SatellitePassRecord
from agrimind.models.user import User
from agrimind.repositories.farm_repository import FarmRepository, PlotRepository
from agrimind.services.audit_service import AuditService
from agrimind.services.farm_service import FarmService
from agrimind.services.iot_service import IotService


class RemoteSensingService:
    @staticmethod
    def list_passes(user: User, farm_id: int | None = None, page: int = 1, per_page: int = 20) -> dict:
        query = SatellitePassRecord.query.order_by(SatellitePassRecord.captured_at.desc(), SatellitePassRecord.id.desc())
        if farm_id is not None:
            farm = FarmRepository.get_by_id(farm_id)
            if not farm:
                raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
            FarmService._ensure_farm_read_access(user, farm)
            query = query.filter(SatellitePassRecord.farm_id == farm_id)
        else:
            farm_ids = IotService._accessible_farm_ids(user)
            if farm_ids is not None:
                if not farm_ids:
                    return {"items": [], "pagination": {"page": 1, "per_page": per_page, "total": 0, "pages": 0, "has_next": False, "has_prev": False}}
                query = query.filter(SatellitePassRecord.farm_id.in_(farm_ids))
        return paginate_query(query, lambda r: r.to_dict(), page, per_page)

    @staticmethod
    def create_pass(user: User, payload: dict) -> dict:
        farm = FarmRepository.get_by_id(payload["farm_id"])
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)

        cloud = float(payload.get("cloud_cover_pct", 0.0))
        qa = "usable" if cloud <= 20.0 else ("partial_cloud" if cloud <= 55.0 else "occluded")
        rec = SatellitePassRecord(
            farm_id=farm.id,
            recorded_by_id=user.id,
            provider=payload["provider"].strip(),
            tile_id=payload["tile_id"].strip().upper(),
            captured_at=payload.get("captured_at") or utcnow(),
            cloud_cover_pct=cloud,
            sun_elevation_deg=payload.get("sun_elevation_deg", 52.0),
            spatial_resolution_m=payload.get("spatial_resolution_m", 10.0),
            qa_status=qa,
            bands_meta_json=payload.get("bands_meta") or {},
        )
        db.session.add(rec)
        db.session.flush()
        AuditService.log(
            action="remote_sensing.pass_logged",
            entity_type="satellite_pass_record",
            entity_id=rec.id,
            actor=user,
            details={"farm_id": farm.id, "tile_id": rec.tile_id, "qa_status": qa},
        )
        db.session.commit()
        return rec.to_dict()

    @staticmethod
    def ingest_plot_spectral(user: User, payload: dict) -> dict:
        plot = PlotRepository.get_by_id(payload["plot_id"])
        if not plot:
            raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
        FarmService._ensure_plot_write_access(user, plot.farm)

        pass_id = payload.get("pass_id")
        if pass_id is not None:
            sat_pass = db.session.get(SatellitePassRecord, pass_id)
            if not sat_pass or sat_pass.farm_id != plot.farm_id:
                raise ApiError("Satellite pass not found for this farm.", status_code=404, code="PASS_NOT_FOUND")

        analysis = analyze_band_grid(payload["pixels"])
        if analysis["valid_pixels"] == 0:
            raise ApiError("All pixels were cloud-masked; cannot compute plot indices.", status_code=400, code="ALL_PIXELS_CLOUD_MASKED")

        means = analysis["means"]
        dist = analysis["vigor_distribution"]
        dominant = max(dist.items(), key=lambda kv: kv[1])[0] if dist else "moderate_vigor"
        valid_pct = round(100.0 - analysis["cloud_cover_pct"], 2)

        idx_rec = PlotVegetationIndex(
            pass_id=pass_id,
            farm_id=plot.farm_id,
            plot_id=plot.id,
            days_after_sowing=int(payload.get("days_after_sowing", 30)),
            ndvi_mean=means["ndvi"],
            ndre_mean=means["ndre"],
            evi_mean=means["evi"],
            ndwi_mean=means["ndwi"],
            ndvi_std=means["ndvi_std"],
            valid_pixel_pct=valid_pct,
            dominant_vigor_class=dominant,
            stress_hotspots_json=analysis["stress_hotspots"],
            vigor_distribution_json=dist,
        )
        db.session.add(idx_rec)
        db.session.flush()
        AuditService.log(
            action="remote_sensing.plot_indices_ingested",
            entity_type="plot_vegetation_index",
            entity_id=idx_rec.id,
            actor=user,
            details={"plot_id": plot.id, "ndvi_mean": means["ndvi"], "dominant_vigor": dominant},
        )
        db.session.commit()
        return idx_rec.to_dict()

    @staticmethod
    def list_plot_indices(user: User, plot_id: int | None = None, farm_id: int | None = None) -> list[dict]:
        query = PlotVegetationIndex.query.order_by(PlotVegetationIndex.days_after_sowing.asc(), PlotVegetationIndex.id.asc())
        if plot_id is not None:
            plot = PlotRepository.get_by_id(plot_id)
            if not plot:
                raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
            FarmService._ensure_plot_read_access(user, plot.farm)
            query = query.filter(PlotVegetationIndex.plot_id == plot_id)
        elif farm_id is not None:
            farm = FarmRepository.get_by_id(farm_id)
            if not farm:
                raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
            FarmService._ensure_farm_read_access(user, farm)
            query = query.filter(PlotVegetationIndex.farm_id == farm_id)
        else:
            farm_ids = IotService._accessible_farm_ids(user)
            if farm_ids is not None:
                if not farm_ids:
                    return []
                query = query.filter(PlotVegetationIndex.farm_id.in_(farm_ids))
        return [item.to_dict() for item in query.limit(100).all()]

    @staticmethod
    def get_plot_phenology(user: User, plot_id: int) -> dict:
        plot = PlotRepository.get_by_id(plot_id)
        if not plot:
            raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
        FarmService._ensure_plot_read_access(user, plot.farm)

        rows = (
            PlotVegetationIndex.query.filter_by(plot_id=plot.id)
            .order_by(PlotVegetationIndex.days_after_sowing.asc())
            .all()
        )
        if len(rows) < 2:
            raise ApiError("At least 2 spectral index passes are required for phenology analysis.", status_code=400, code="INSUFFICIENT_PASSES")
        series = [{"days_after_sowing": r.days_after_sowing, "ndvi": float(r.ndvi_mean)} for r in rows]
        report = analyze_phenology_series(series)
        return {"plot_id": plot.id, "plot_name": plot.name, **report}

    @staticmethod
    def create_drone_flight(user: User, payload: dict) -> dict:
        plot = PlotRepository.get_by_id(payload["plot_id"])
        if not plot:
            raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
        FarmService._ensure_plot_write_access(user, plot.farm)

        area_m2 = float(plot.area_acres) * 4046.86
        effective_swath = float(payload["swath_width_m"]) * (1.0 - float(payload["overlap_pct"]) / 100.0)
        effective_swath = max(1.5, effective_swath)
        track_length_m = area_m2 / effective_swath
        speed = float(payload["cruise_speed_ms"])
        turn_overhead_s = max(10, int(math.sqrt(area_m2) / effective_swath)) * 4.5
        flight_minutes = round(((track_length_m / speed) + turn_overhead_s) / 60.0, 2)
        batteries = max(1, math.ceil(flight_minutes / 22.0))

        code = f"UAV-{uuid.uuid4().hex[:6].upper()}"
        plan = DroneFlightPlan(
            farm_id=plot.farm_id,
            plot_id=plot.id,
            created_by_id=user.id,
            mission_code=code,
            mission_type=payload["mission_type"],
            altitude_m=payload["altitude_m"],
            swath_width_m=payload["swath_width_m"],
            overlap_pct=payload["overlap_pct"],
            cruise_speed_ms=speed,
            estimated_flight_minutes=flight_minutes,
            battery_packs_required=batteries,
            scheduled_date=payload["scheduled_date"],
            status="planned",
            waypoints_summary_json={
                "area_m2": round(area_m2, 1),
                "effective_swath_m": round(effective_swath, 2),
                "total_track_length_m": round(track_length_m, 1),
                "gsd_cm_px": round(float(payload["altitude_m"]) * 0.085, 2),
            },
        )
        db.session.add(plan)
        db.session.flush()
        AuditService.log(
            action="remote_sensing.drone_flight_planned",
            entity_type="drone_flight_plan",
            entity_id=plan.id,
            actor=user,
            details={"mission_code": code, "plot_id": plot.id, "flight_minutes": flight_minutes},
        )
        db.session.commit()
        return plan.to_dict()

    @staticmethod
    def list_drone_flights(user: User, plot_id: int | None = None) -> list[dict]:
        query = DroneFlightPlan.query.order_by(DroneFlightPlan.scheduled_date.desc(), DroneFlightPlan.id.desc())
        if plot_id is not None:
            plot = PlotRepository.get_by_id(plot_id)
            if not plot:
                raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
            FarmService._ensure_plot_read_access(user, plot.farm)
            query = query.filter(DroneFlightPlan.plot_id == plot_id)
        else:
            farm_ids = IotService._accessible_farm_ids(user)
            if farm_ids is not None:
                if not farm_ids:
                    return []
                query = query.filter(DroneFlightPlan.farm_id.in_(farm_ids))
        return [p.to_dict() for p in query.limit(50).all()]

    @staticmethod
    def transition_drone_flight(user: User, flight_id: int, status: str) -> dict:
        plan = db.session.get(DroneFlightPlan, flight_id)
        if not plan:
            raise ApiError("Drone flight plan not found.", status_code=404, code="FLIGHT_NOT_FOUND")
        FarmService._ensure_plot_write_access(user, plan.farm)
        if status not in {"in_flight", "completed", "cancelled"}:
            raise ApiError("Invalid flight status transition.", status_code=400, code="INVALID_STATUS")
        plan.status = status
        AuditService.log(
            action=f"remote_sensing.drone_flight_{status}",
            entity_type="drone_flight_plan",
            entity_id=plan.id,
            actor=user,
            details={"status": status},
        )
        db.session.commit()
        return plan.to_dict()
