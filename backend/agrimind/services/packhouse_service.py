"""Phase 9 Cold-Chain Packhouse & Q10 Kinetics Service."""

from __future__ import annotations

import uuid

from ml.inference.cold_chain_spoilage_kinetics import COMMODITY_KINETICS, simulate_cold_chain_quality

from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.base import utcnow
from agrimind.models.packhouse_ops import (
    ColdChamberTelemetry,
    PackhouseDispatchManifest,
    PackhouseFacility,
    PreCoolingBatch,
)
from agrimind.models.user import User
from agrimind.repositories.farm_repository import FarmRepository
from agrimind.services.audit_service import AuditService
from agrimind.services.farm_service import FarmService
from agrimind.services.iot_service import IotService


class PackhouseService:
    @staticmethod
    def list_facilities(user: User) -> list[dict]:
        query = PackhouseFacility.query.order_by(PackhouseFacility.id.desc())
        farm_ids = IotService._accessible_farm_ids(user)
        if farm_ids is not None:
            if not farm_ids:
                return []
            query = query.filter(PackhouseFacility.farm_id.in_(farm_ids))
        return [f.to_dict() for f in query.all()]

    @staticmethod
    def create_facility(user: User, payload: dict) -> dict:
        farm = FarmRepository.get_by_id(payload["farm_id"])
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)
        fac = PackhouseFacility(
            farm_id=farm.id,
            managed_by_id=user.id,
            facility_code=f"PKH-{uuid.uuid4().hex[:6].upper()}",
            name=payload["name"].strip(),
            chamber_count=int(payload.get("chamber_count", 2)),
            capacity_tonnes=float(payload["capacity_tonnes"]),
            refrigerant_type=payload.get("refrigerant_type", "R-717_Ammonia"),
            rated_cop=float(payload.get("rated_cop", 3.2)),
        )
        db.session.add(fac)
        db.session.commit()
        return fac.to_dict()

    @staticmethod
    def create_precooling_batch(user: User, payload: dict) -> dict:
        fac = db.session.get(PackhouseFacility, payload["facility_id"])
        if not fac:
            raise ApiError("Packhouse facility not found.", status_code=404, code="FACILITY_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, fac.farm)

        comm = payload["commodity"].strip().lower()
        if comm not in COMMODITY_KINETICS:
            raise ApiError(f"Unsupported commodity '{comm}'.", status_code=400, code="UNSUPPORTED_COMMODITY")

        entry_t = float(payload["pulp_entry_temp_c"])
        target_t = float(payload.get("target_core_temp_c", COMMODITY_KINETICS[comm]["opt_temp_c"]))
        # Simulate initial 6-hour pull-down ramp
        ramp = [entry_t - ((entry_t - target_t) * (i / 6.0)) for i in range(6)]
        kin = simulate_cold_chain_quality(comm, ramp, lot_mass_tonnes=float(payload["mass_tonnes"]))

        batch = PreCoolingBatch(
            facility_id=fac.id,
            farm_id=fac.farm_id,
            created_by_id=user.id,
            batch_code=f"PCB-{uuid.uuid4().hex[:6].upper()}",
            commodity=comm,
            mass_tonnes=float(payload["mass_tonnes"]),
            pulp_entry_temp_c=entry_t,
            target_core_temp_c=target_t,
            cooling_method=payload.get("cooling_method", "forced_air"),
            remaining_shelf_days=kin["remaining_shelf_life_days_at_optimal"],
            quality_score_pct=kin["quality_score_pct"],
            dispatch_priority=kin["dispatch_priority"],
            status="cooled",
        )
        db.session.add(batch)
        db.session.commit()
        return batch.to_dict()

    @staticmethod
    def list_batches(user: User, facility_id: int | None = None) -> list[dict]:
        query = PreCoolingBatch.query.order_by(PreCoolingBatch.remaining_shelf_days.asc())
        if facility_id is not None:
            fac = db.session.get(PackhouseFacility, facility_id)
            if not fac:
                raise ApiError("Facility not found.", status_code=404, code="FACILITY_NOT_FOUND")
            FarmService._ensure_farm_read_access(user, fac.farm)
            query = query.filter(PreCoolingBatch.facility_id == facility_id)
        else:
            farm_ids = IotService._accessible_farm_ids(user)
            if farm_ids is not None:
                if not farm_ids:
                    return []
                query = query.filter(PreCoolingBatch.farm_id.in_(farm_ids))
        return [b.to_dict() for b in query.all()]

    @staticmethod
    def ingest_chamber_telemetry(user: User, payload: dict) -> dict:
        fac = db.session.get(PackhouseFacility, payload["facility_id"])
        if not fac:
            raise ApiError("Facility not found.", status_code=404, code="FACILITY_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, fac.farm)

        batch = db.session.get(PreCoolingBatch, payload["batch_id"]) if payload.get("batch_id") else None
        temps = [float(t) for t in (payload.get("hourly_temps_c") or [payload.get("chamber_temp_c", 4.0)])]
        telemetry_rows = []
        for t in temps:
            row = ColdChamberTelemetry(
                facility_id=fac.id,
                batch_id=batch.id if batch else None,
                chamber_code=payload.get("chamber_code", "CH-01"),
                chamber_temp_c=t,
                relative_humidity_pct=float(payload.get("relative_humidity_pct", 90.0)),
                compressor_kwh=float(payload.get("compressor_kwh", 10.5)),
                door_open_minutes=int(payload.get("door_open_minutes", 0)),
                recorded_at=utcnow(),
            )
            db.session.add(row)
            telemetry_rows.append(row)

        kinetics_report = None
        if batch:
            kinetics_report = simulate_cold_chain_quality(batch.commodity, temps, lot_mass_tonnes=float(batch.mass_tonnes))
            batch.remaining_shelf_days = max(0.0, float(batch.remaining_shelf_days) - (kinetics_report["equivalent_optimal_hours_consumed"] / 24.0))
            batch.quality_score_pct = min(float(batch.quality_score_pct), kinetics_report["quality_score_pct"])
            if batch.remaining_shelf_days < 4.0 or kinetics_report["dispatch_priority"] == "urgent_fefo":
                batch.dispatch_priority = "urgent_fefo"

        db.session.commit()
        return {
            "facility_id": fac.id,
            "readings_logged": len(telemetry_rows),
            "batch": batch.to_dict() if batch else None,
            "kinetics": kinetics_report,
        }

    @staticmethod
    def dispatch_fefo(user: User, batch_id: int, payload: dict) -> dict:
        batch = db.session.get(PreCoolingBatch, batch_id)
        if not batch:
            raise ApiError("Pre-cooling batch not found.", status_code=404, code="BATCH_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, batch.facility.farm)
        if batch.status == "dispatched":
            raise ApiError("Batch already dispatched.", status_code=409, code="ALREADY_DISPATCHED")

        qty = float(payload.get("dispatched_tonnes", batch.mass_tonnes))
        if qty <= 0 or qty > float(batch.mass_tonnes):
            raise ApiError("Invalid dispatched_tonnes.", status_code=400, code="INVALID_MASS")

        fefo_score = round(100.0 / max(0.5, float(batch.remaining_shelf_days)), 2)
        manifest = PackhouseDispatchManifest(
            batch_id=batch.id,
            facility_id=batch.facility_id,
            dispatched_by_id=user.id,
            manifest_code=f"MAN-{uuid.uuid4().hex[:6].upper()}",
            buyer_destination=payload["buyer_destination"].strip(),
            dispatched_tonnes=qty,
            reefer_setpoint_c=float(payload.get("reefer_setpoint_c", batch.target_core_temp_c)),
            fefo_rank_score=fefo_score,
            dispatched_at=utcnow(),
        )
        batch.status = "dispatched"
        db.session.add(manifest)
        db.session.flush()
        AuditService.log("packhouse.fefo_dispatched", "packhouse_dispatch_manifest", manifest.id, actor=user, details={"batch_code": batch.batch_code})
        db.session.commit()
        return manifest.to_dict()

    @staticmethod
    def list_manifests(user: User) -> list[dict]:
        query = PackhouseDispatchManifest.query.order_by(PackhouseDispatchManifest.dispatched_at.desc())
        farm_ids = IotService._accessible_farm_ids(user)
        if farm_ids is not None:
            if not farm_ids:
                return []
            query = query.join(PackhouseFacility, PackhouseDispatchManifest.facility_id == PackhouseFacility.id).filter(
                PackhouseFacility.farm_id.in_(farm_ids)
            )
        return [m.to_dict() for m in query.limit(50).all()]
