"""Phase 6 Post-Harvest Warehouse Storage & SHA-256 Farm-to-Fork Traceability Service."""

import hashlib
import secrets

from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.base import utcnow
from agrimind.models.user import User
from agrimind.models.warehouse_traceability import TraceabilityEvent, WarehouseStorageLot
from agrimind.repositories.farm_repository import FarmRepository, PlotRepository
from agrimind.services.audit_service import AuditService
from agrimind.services.farm_service import FarmService
from agrimind.services.iot_service import IotService


def _compute_spoilage_risk(target_temp_c: float, current_temp_c: float, humidity_pct: float, storage_mode: str) -> float:
    temp_dev = abs(current_temp_c - target_temp_c)
    base = 2.5 if storage_mode in {"cold_room", "controlled_atmosphere"} else 4.0
    risk = base + (temp_dev * 3.8) + max(0.0, (humidity_pct - 75.0) * 0.45)
    return round(min(98.0, max(1.0, risk)), 2)


def _hash_event(lot_id: int, previous_hash: str, stage: str, location: str, recorded_iso: str) -> str:
    payload = f"{lot_id}|{previous_hash}|{stage}|{location}|{recorded_iso}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class TraceabilityService:
    @staticmethod
    def list_lots(user: User, farm_id: int | None = None) -> list[dict]:
        query = WarehouseStorageLot.query.order_by(WarehouseStorageLot.created_at.desc())
        if farm_id is not None:
            farm = FarmRepository.get_by_id(farm_id)
            if not farm:
                raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
            FarmService._ensure_farm_read_access(user, farm)
            query = query.filter(WarehouseStorageLot.farm_id == farm_id)
        else:
            farm_ids = IotService._accessible_farm_ids(user)
            if farm_ids is not None:
                if not farm_ids:
                    return []
                query = query.filter(WarehouseStorageLot.farm_id.in_(farm_ids))
        return [lot.to_dict(include_events=True) for lot in query.all()]

    @staticmethod
    def create_lot(user: User, payload: dict) -> dict:
        farm = FarmRepository.get_by_id(payload["farm_id"])
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)

        plot_id = payload.get("plot_id")
        if plot_id is not None:
            plot = PlotRepository.get_by_id(plot_id)
            if not plot or plot.farm_id != farm.id:
                raise ApiError("Plot does not belong to selected farm.", status_code=400, code="INVALID_PLOT")

        batch_code = f"LOT-{secrets.token_hex(4).upper()}"
        target_t = float(payload.get("target_temp_c", 4.0))
        curr_t = float(payload.get("current_temp_c", 4.0))
        humid = float(payload.get("humidity_pct", 65.0))
        mode = payload.get("storage_mode", "cold_room")
        risk = _compute_spoilage_risk(target_t, curr_t, humid, mode)
        genesis_hash = hashlib.sha256(f"{batch_code}|{farm.id}|{payload['crop_name']}".encode("utf-8")).hexdigest()

        lot = WarehouseStorageLot(
            farm_id=farm.id,
            plot_id=plot_id,
            listing_id=payload.get("listing_id"),
            created_by_id=user.id,
            batch_code=batch_code,
            warehouse_name=payload["warehouse_name"].strip(),
            crop_name=payload["crop_name"].strip(),
            variety=payload.get("variety"),
            storage_mode=mode,
            quantity_kg=payload["quantity_kg"],
            remaining_kg=payload["quantity_kg"],
            target_temp_c=target_t,
            current_temp_c=curr_t,
            humidity_pct=humid,
            moisture_pct=payload.get("moisture_pct"),
            spoilage_risk_pct=risk,
            stored_at=payload["stored_at"],
            best_before_date=payload.get("best_before_date"),
            status="stored",
            passport_hash=genesis_hash,
        )
        db.session.add(lot)
        db.session.flush()

        now = utcnow()
        init_hash = _hash_event(lot.id, genesis_hash, "stored", lot.warehouse_name, now.isoformat())
        db.session.add(
            TraceabilityEvent(
                lot_id=lot.id,
                actor_id=user.id,
                event_stage="stored",
                location_name=lot.warehouse_name,
                temperature_c=curr_t,
                notes=f"Initial warehouse intake ({lot.quantity_kg} kg {lot.crop_name}).",
                previous_hash=genesis_hash,
                event_hash=init_hash,
                recorded_at=now,
            )
        )
        lot.passport_hash = init_hash

        AuditService.log(
            action="marketplace.storage_lot_created",
            entity_type="warehouse_storage_lot",
            entity_id=lot.id,
            actor=user,
            details={"batch_code": batch_code, "quantity_kg": float(lot.quantity_kg)},
        )
        db.session.commit()
        return lot.to_dict()

    @staticmethod
    def record_event(user: User, lot_id: int, payload: dict) -> dict:
        lot = db.session.get(WarehouseStorageLot, lot_id)
        if not lot:
            raise ApiError("Warehouse storage lot not found.", status_code=404, code="LOT_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, lot.farm)

        last_event = lot.events[-1] if lot.events else None
        prev_hash = last_event.event_hash if last_event else lot.passport_hash
        now = utcnow()
        loc = payload["location_name"].strip()
        stage = payload["event_stage"]
        evt_hash = _hash_event(lot.id, prev_hash, stage, loc, now.isoformat())

        if payload.get("temperature_c") is not None:
            lot.current_temp_c = payload["temperature_c"]
            lot.spoilage_risk_pct = _compute_spoilage_risk(
                float(lot.target_temp_c),
                float(payload["temperature_c"]),
                float(lot.humidity_pct),
                lot.storage_mode,
            )

        if stage == "dispatched":
            lot.status = "dispatched"

        evt = TraceabilityEvent(
            lot_id=lot.id,
            actor_id=user.id,
            event_stage=stage,
            location_name=loc,
            temperature_c=payload.get("temperature_c"),
            notes=payload.get("notes"),
            previous_hash=prev_hash,
            event_hash=evt_hash,
            recorded_at=now,
        )
        db.session.add(evt)
        lot.passport_hash = evt_hash
        db.session.flush()
        AuditService.log(
            action="marketplace.traceability_event_logged",
            entity_type="traceability_event",
            entity_id=evt.id,
            actor=user,
            details={"batch_code": lot.batch_code, "stage": stage},
        )
        db.session.commit()
        return evt.to_dict()

    @staticmethod
    def verify_passport(batch_code: str) -> dict:
        lot = WarehouseStorageLot.query.filter_by(batch_code=batch_code.strip().upper()).first()
        if not lot:
            raise ApiError("Traceability batch passport not found.", status_code=404, code="PASSPORT_NOT_FOUND")

        events = lot.events
        chain_valid = True
        for i, evt in enumerate(events):
            expected = _hash_event(
                lot.id,
                evt.previous_hash,
                evt.event_stage,
                evt.location_name,
                evt.recorded_at.isoformat(),
            )
            if expected != evt.event_hash:
                chain_valid = False
                break
            if i > 0 and evt.previous_hash != events[i - 1].event_hash:
                chain_valid = False
                break

        return {
            "batch_code": lot.batch_code,
            "chain_valid": chain_valid,
            "current_passport_hash": lot.passport_hash,
            "lot": lot.to_dict(include_events=True),
        }
