"""Phase 9 Solar Microgrid, VFD Pump & Aquifer Sustainability Service."""

from __future__ import annotations

from datetime import date
import uuid

from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.energy_aquifer import AquiferDrawdownLog, NetMeteringFeedIn, SolarPumpArray
from agrimind.models.finance import FinanceTransaction
from agrimind.models.user import User
from agrimind.repositories.farm_repository import FarmRepository
from agrimind.services.farm_service import FarmService
from agrimind.services.iot_service import IotService


class EnergyAquiferService:
    @staticmethod
    def create_array(user: User, payload: dict) -> dict:
        farm = FarmRepository.get_by_id(payload["farm_id"])
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)
        arr = SolarPumpArray(
            farm_id=farm.id,
            managed_by_id=user.id,
            array_code=f"SOL-{uuid.uuid4().hex[:6].upper()}",
            rated_kwp=float(payload["rated_kwp"]),
            pump_hp=float(payload["pump_hp"]),
            borewell_depth_m=float(payload.get("borewell_depth_m", 65.0)),
            mppt_efficiency_pct=float(payload.get("mppt_efficiency_pct", 96.5)),
            grid_export_tariff_inr_kwh=float(payload.get("grid_export_tariff_inr_kwh", 3.45)),
        )
        db.session.add(arr)
        db.session.commit()
        return arr.to_dict()

    @staticmethod
    def list_arrays(user: User) -> list[dict]:
        query = SolarPumpArray.query.order_by(SolarPumpArray.id.desc())
        farm_ids = IotService._accessible_farm_ids(user)
        if farm_ids is not None:
            if not farm_ids:
                return []
            query = query.filter(SolarPumpArray.farm_id.in_(farm_ids))
        return [a.to_dict() for a in query.all()]

    @staticmethod
    def log_aquifer_drawdown(user: User, payload: dict) -> dict:
        arr = db.session.get(SolarPumpArray, payload["array_id"])
        if not arr:
            raise ApiError("Solar pump array not found.", status_code=404, code="ARRAY_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, arr.farm)

        static_m = float(payload["static_water_level_m"])
        pumping_m = max(static_m, float(payload["pumping_water_level_m"]))
        drawdown = round(pumping_m - static_m, 2)
        ext = max(0.1, float(payload["extraction_m3"]))
        recharge = max(0.0, float(payload.get("estimated_recharge_m3", ext * 0.8)))

        head_ratio = drawdown / max(5.0, float(arr.borewell_depth_m) - static_m)
        recharge_ratio = min(1.2, recharge / ext)
        sust_index = round(max(0.0, min(100.0, (1.0 - min(0.8, head_ratio)) * 55.0 + recharge_ratio * 45.0)), 2)
        stress = "safe" if sust_index >= 70.0 else ("caution_overdraft" if sust_index >= 45.0 else "critical_depletion")

        log = AquiferDrawdownLog(
            array_id=arr.id,
            farm_id=arr.farm_id,
            log_date=date.fromisoformat(str(payload.get("log_date") or date.today().isoformat())),
            static_water_level_m=static_m,
            pumping_water_level_m=pumping_m,
            drawdown_m=drawdown,
            extraction_m3=ext,
            estimated_recharge_m3=recharge,
            sustainability_index=sust_index,
            stress_flag=stress,
        )
        db.session.add(log)
        db.session.commit()
        return log.to_dict()

    @staticmethod
    def list_aquifer_logs(user: User) -> list[dict]:
        query = AquiferDrawdownLog.query.order_by(AquiferDrawdownLog.log_date.desc(), AquiferDrawdownLog.id.desc())
        farm_ids = IotService._accessible_farm_ids(user)
        if farm_ids is not None:
            if not farm_ids:
                return []
            query = query.filter(AquiferDrawdownLog.farm_id.in_(farm_ids))
        return [l.to_dict() for l in query.limit(60).all()]

    @staticmethod
    def log_net_metering(user: User, payload: dict) -> dict:
        arr = db.session.get(SolarPumpArray, payload["array_id"])
        if not arr:
            raise ApiError("Solar pump array not found.", status_code=404, code="ARRAY_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, arr.farm)

        gen = max(0.0, float(payload["generated_kwh"]))
        used = max(0.0, min(gen, float(payload["self_consumed_kwh"])))
        exported = round(gen - used, 2)
        rev = round(exported * float(arr.grid_export_tariff_inr_kwh), 2)
        co2_kg = round(gen * 0.82, 2)  # CEA India grid emission factor ~0.82 kg CO2/kWh
        bill_dt = date.fromisoformat(str(payload.get("billing_date") or date.today().isoformat()))

        rec = NetMeteringFeedIn(
            array_id=arr.id,
            farm_id=arr.farm_id,
            recorded_by_id=user.id,
            billing_date=bill_dt,
            generated_kwh=gen,
            self_consumed_kwh=used,
            exported_kwh=exported,
            feed_in_revenue_inr=rev,
            co2_avoided_kg=co2_kg,
        )
        db.session.add(rec)
        if rev > 0:
            db.session.add(
                FinanceTransaction(
                    farm_id=arr.farm_id,
                    recorded_by_id=user.id,
                    entry_type="income",
                    category="other",
                    amount=rev,
                    transaction_date=bill_dt,
                    counterparty="KUSUM Solar Grid Feed-In",
                    reference_code=arr.array_code,
                    notes=f"Exported {exported} kWh @ {arr.grid_export_tariff_inr_kwh}/kWh",
                )
            )
        db.session.commit()
        return rec.to_dict()

    @staticmethod
    def list_net_metering(user: User) -> list[dict]:
        query = NetMeteringFeedIn.query.order_by(NetMeteringFeedIn.billing_date.desc())
        farm_ids = IotService._accessible_farm_ids(user)
        if farm_ids is not None:
            if not farm_ids:
                return []
            query = query.filter(NetMeteringFeedIn.farm_id.in_(farm_ids))
        return [r.to_dict() for r in query.limit(60).all()]
