"""Phase 10 Custom Hiring Center (CHC) & Drone-as-a-Service Dispatch Service."""

from __future__ import annotations

from datetime import date
import uuid

from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.chc_fleet import ChcOperatorDispatch, ChcServiceCenter
from agrimind.models.finance import FinanceTransaction
from agrimind.models.user import User
from agrimind.repositories.farm_repository import FarmRepository
from agrimind.services.farm_service import FarmService
from agrimind.services.iot_service import IotService

DEFAULT_SERVICE_RATES = {
    "drone_spray": 450.0,
    "combine_harvest": 1800.0,
    "laser_levelling": 1100.0,
    "zero_till_sowing": 950.0,
}


class ChcFleetService:
    @staticmethod
    def create_center(user: User, payload: dict) -> dict:
        farm = FarmRepository.get_by_id(payload["farm_id"])
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)
        c = ChcServiceCenter(
            farm_id=farm.id,
            managed_by_id=user.id,
            hub_code=f"CHC-{uuid.uuid4().hex[:6].upper()}",
            center_name=payload["center_name"].strip(),
            district=payload.get("district", farm.district).strip(),
            service_radius_km=float(payload.get("service_radius_km", 25.0)),
            drone_units=int(payload.get("drone_units", 2)),
            tractor_units=int(payload.get("tractor_units", 4)),
        )
        db.session.add(c)
        db.session.commit()
        return c.to_dict()

    @staticmethod
    def list_centers(user: User) -> list[dict]:
        query = ChcServiceCenter.query.order_by(ChcServiceCenter.id.desc())
        farm_ids = IotService._accessible_farm_ids(user)
        if farm_ids is not None:
            if not farm_ids:
                return []
            query = query.filter(ChcServiceCenter.farm_id.in_(farm_ids))
        return [c.to_dict() for c in query.all()]

    @staticmethod
    def create_dispatch(user: User, payload: dict) -> dict:
        center = db.session.get(ChcServiceCenter, payload["center_id"])
        if not center:
            raise ApiError("CHC service center not found.", status_code=404, code="CENTER_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, FarmRepository.get_by_id(center.farm_id))

        svc_type = payload["service_type"].strip()
        acres = max(0.25, float(payload["acres_serviced"]))
        rate = float(payload.get("rate_per_acre_inr") or DEFAULT_SERVICE_RATES.get(svc_type, 800.0))
        fee = round(acres * rate, 2)
        sched_dt = date.fromisoformat(str(payload.get("scheduled_date") or date.today().isoformat()))

        d = ChcOperatorDispatch(
            center_id=center.id,
            farm_id=center.farm_id,
            requested_by_id=user.id,
            dispatch_code=f"DSP-{uuid.uuid4().hex[:6].upper()}",
            service_type=svc_type,
            operator_name=payload["operator_name"].strip(),
            scheduled_date=sched_dt,
            acres_serviced=acres,
            rate_per_acre_inr=rate,
            total_fee_inr=fee,
        )
        db.session.add(d)
        db.session.commit()
        return d.to_dict()

    @staticmethod
    def complete_dispatch(user: User, dispatch_id: int) -> dict:
        d = db.session.get(ChcOperatorDispatch, dispatch_id)
        if not d:
            raise ApiError("Dispatch not found.", status_code=404, code="DISPATCH_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, FarmRepository.get_by_id(d.farm_id))
        if d.status == "completed":
            raise ApiError("Dispatch already completed.", status_code=409, code="ALREADY_COMPLETED")
        d.status = "completed"
        db.session.add(
            FinanceTransaction(
                farm_id=d.farm_id,
                recorded_by_id=user.id,
                entry_type="expense",
                category="equipment_rental",
                amount=float(d.total_fee_inr),
                transaction_date=date.today(),
                counterparty=d.center.center_name if d.center else "CHC Hub",
                reference_code=d.dispatch_code,
                notes=f"CHC {d.service_type} ({d.acres_serviced} acres)",
            )
        )
        db.session.commit()
        return d.to_dict()

    @staticmethod
    def list_dispatches(user: User) -> list[dict]:
        query = ChcOperatorDispatch.query.order_by(ChcOperatorDispatch.scheduled_date.desc())
        farm_ids = IotService._accessible_farm_ids(user)
        if farm_ids is not None:
            if not farm_ids:
                return []
            query = query.filter(ChcOperatorDispatch.farm_id.in_(farm_ids))
        return [d.to_dict() for d in query.all()]
