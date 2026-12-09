"""Phase 10 Apiculture, Pollination & Honey Grading Service."""

from __future__ import annotations

from datetime import date, timedelta
import uuid

from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.apiculture import ApiaryColony, HoneyHarvestLot, PollinationContract
from agrimind.models.finance import FinanceTransaction
from agrimind.models.user import User
from agrimind.repositories.farm_repository import FarmRepository
from agrimind.services.farm_service import FarmService
from agrimind.services.iot_service import IotService

POLLINATION_BOOST_BY_CROP = {
    "mustard": 24.0,
    "sunflower": 32.0,
    "apple": 40.0,
    "pomegranate": 28.0,
    "watermelon": 35.0,
    "cucumber": 30.0,
    "cotton": 16.0,
}


class ApicultureService:
    @staticmethod
    def create_colony(user: User, payload: dict) -> dict:
        farm = FarmRepository.get_by_id(payload["farm_id"])
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)
        varroa = float(payload.get("varroa_mite_pct", 1.2))
        brood = float(payload.get("brood_frames_avg", 6.5))
        health = "varroa_alert" if varroa > 3.0 else ("weak_requenning_needed" if brood < 3.5 else "strong")
        col = ApiaryColony(
            farm_id=farm.id,
            managed_by_id=user.id,
            colony_code=f"API-{uuid.uuid4().hex[:6].upper()}",
            species=payload.get("species", "Apis mellifera"),
            box_count=int(payload.get("box_count", 10)),
            queen_age_months=int(payload.get("queen_age_months", 8)),
            brood_frames_avg=brood,
            varroa_mite_pct=varroa,
            floral_forage_source=payload.get("floral_forage_source", "Mustard & Sunflower"),
            health_status=health,
        )
        db.session.add(col)
        db.session.commit()
        return col.to_dict()

    @staticmethod
    def list_colonies(user: User) -> list[dict]:
        query = ApiaryColony.query.order_by(ApiaryColony.id.desc())
        farm_ids = IotService._accessible_farm_ids(user)
        if farm_ids is not None:
            if not farm_ids:
                return []
            query = query.filter(ApiaryColony.farm_id.in_(farm_ids))
        return [c.to_dict() for c in query.all()]

    @staticmethod
    def create_pollination_contract(user: User, payload: dict) -> dict:
        col = db.session.get(ApiaryColony, payload["colony_id"])
        if not col:
            raise ApiError("Apiary colony not found.", status_code=404, code="COLONY_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, col.farm)
        hives = int(payload["hives_deployed"])
        if hives <= 0 or hives > col.box_count:
            raise ApiError("hives_deployed must be between 1 and colony box_count.", status_code=400, code="INVALID_HIVES")

        crop = payload["target_crop"].strip().lower()
        boost = POLLINATION_BOOST_BY_CROP.get(crop, 18.0)
        start_dt = date.fromisoformat(str(payload.get("start_date") or date.today().isoformat()))
        end_dt = date.fromisoformat(str(payload.get("end_date") or (start_dt + timedelta(days=25)).isoformat()))
        fee = float(payload.get("rental_fee_inr", hives * 1200.0))

        con = PollinationContract(
            colony_id=col.id,
            farm_id=col.farm_id,
            plot_id=payload.get("plot_id"),
            contract_code=f"POL-{uuid.uuid4().hex[:6].upper()}",
            target_crop=payload["target_crop"].strip(),
            hives_deployed=hives,
            start_date=start_dt,
            end_date=end_dt,
            rental_fee_inr=fee,
            estimated_yield_boost_pct=boost,
        )
        db.session.add(con)
        db.session.commit()
        return con.to_dict()

    @staticmethod
    def list_contracts(user: User) -> list[dict]:
        query = PollinationContract.query.order_by(PollinationContract.id.desc())
        farm_ids = IotService._accessible_farm_ids(user)
        if farm_ids is not None:
            if not farm_ids:
                return []
            query = query.filter(PollinationContract.farm_id.in_(farm_ids))
        return [c.to_dict() for c in query.all()]

    @staticmethod
    def harvest_honey_lot(user: User, payload: dict) -> dict:
        col = db.session.get(ApiaryColony, payload["colony_id"])
        if not col:
            raise ApiError("Apiary colony not found.", status_code=404, code="COLONY_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, col.farm)

        qty = float(payload["quantity_kg"])
        moist = float(payload["moisture_pct"])
        hmf = float(payload.get("hmf_mg_kg", 12.0))
        nmr = bool(payload.get("nmr_authentic", True))
        if moist <= 20.0 and hmf <= 40.0 and nmr:
            grade = "AGMARK Special"
            rate = 420.0
        elif moist <= 22.0 and hmf <= 80.0 and nmr:
            grade = "AGMARK Grade A"
            rate = 340.0
        else:
            grade = "Industrial / Re-dehydrate"
            rate = 180.0

        val = round(qty * float(payload.get("price_per_kg_inr") or rate), 2)
        h_dt = date.fromisoformat(str(payload.get("harvest_date") or date.today().isoformat()))
        lot = HoneyHarvestLot(
            colony_id=col.id,
            farm_id=col.farm_id,
            harvested_by_id=user.id,
            lot_code=f"HNY-{uuid.uuid4().hex[:6].upper()}",
            harvest_date=h_dt,
            floral_origin=payload.get("floral_origin") or col.floral_forage_source,
            quantity_kg=qty,
            moisture_pct=moist,
            hmf_mg_kg=hmf,
            nmr_authentic=nmr,
            agmark_grade=grade,
            valuation_inr=val,
        )
        db.session.add(lot)
        db.session.add(
            FinanceTransaction(
                farm_id=col.farm_id,
                recorded_by_id=user.id,
                entry_type="income",
                category="harvest_sale",
                amount=val,
                transaction_date=h_dt,
                counterparty="Apiary Honey Pool",
                reference_code=lot.lot_code,
                notes=f"Honey harvest {qty}kg ({grade})",
            )
        )
        db.session.commit()
        return lot.to_dict()

    @staticmethod
    def list_honey_lots(user: User) -> list[dict]:
        query = HoneyHarvestLot.query.order_by(HoneyHarvestLot.harvest_date.desc())
        farm_ids = IotService._accessible_farm_ids(user)
        if farm_ids is not None:
            if not farm_ids:
                return []
            query = query.filter(HoneyHarvestLot.farm_id.in_(farm_ids))
        return [l.to_dict() for l in query.all()]
