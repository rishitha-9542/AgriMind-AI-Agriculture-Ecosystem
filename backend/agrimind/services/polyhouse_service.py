"""Phase 10 Protected Cultivation & Hydroponics Service."""

from __future__ import annotations

import uuid

from ml.inference.greenhouse_vpd_controller import recommend_greenhouse_actuators

from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.polyhouse import HydroponicNutrientDose, PolyhouseBay
from agrimind.models.user import User
from agrimind.repositories.farm_repository import FarmRepository
from agrimind.services.farm_service import FarmService
from agrimind.services.iot_service import IotService


class PolyhouseService:
    @staticmethod
    def create_bay(user: User, payload: dict) -> dict:
        farm = FarmRepository.get_by_id(payload["farm_id"])
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)
        bay = PolyhouseBay(
            farm_id=farm.id,
            created_by_id=user.id,
            bay_code=f"PLY-{uuid.uuid4().hex[:6].upper()}",
            structure_type=payload.get("structure_type", "naturally_ventilated_polyhouse"),
            area_sqm=float(payload["area_sqm"]),
            active_crop=payload["active_crop"].strip(),
            growing_medium=payload.get("growing_medium", "cocopeat_slab"),
            target_ec_ds_m=float(payload.get("target_ec_ds_m", 2.2)),
            target_ph=float(payload.get("target_ph", 5.9)),
        )
        db.session.add(bay)
        db.session.commit()
        return bay.to_dict()

    @staticmethod
    def list_bays(user: User) -> list[dict]:
        query = PolyhouseBay.query.order_by(PolyhouseBay.id.desc())
        farm_ids = IotService._accessible_farm_ids(user)
        if farm_ids is not None:
            if not farm_ids:
                return []
            query = query.filter(PolyhouseBay.farm_id.in_(farm_ids))
        return [b.to_dict() for b in query.all()]

    @staticmethod
    def log_reservoir_dose(user: User, payload: dict) -> dict:
        bay = db.session.get(PolyhouseBay, payload["bay_id"])
        if not bay:
            raise ApiError("Polyhouse bay not found.", status_code=404, code="BAY_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, FarmRepository.get_by_id(bay.farm_id))

        ec = float(payload["measured_ec_ds_m"])
        ph = float(payload["measured_ph"])
        temp_c = float(payload.get("inside_temp_c", 28.0))
        rh_pct = float(payload.get("inside_rh_pct", 65.0))
        reservoir_l = float(payload.get("reservoir_liters", 1000.0))

        ec_deficit = max(0.0, float(bay.target_ec_ds_m) - ec)
        stock_ml = round(ec_deficit * reservoir_l * 1.8, 2)
        ph_diff = abs(ph - float(bay.target_ph))
        acid_ml = round(ph_diff * reservoir_l * 0.15, 2) if ph_diff > 0.15 else 0.0

        climate = recommend_greenhouse_actuators(temp_c, rh_pct, crop_stage=payload.get("crop_stage", "vegetative"))
        dose = HydroponicNutrientDose(
            bay_id=bay.id,
            farm_id=bay.farm_id,
            measured_ec_ds_m=ec,
            measured_ph=ph,
            inside_temp_c=temp_c,
            inside_rh_pct=rh_pct,
            vpd_kpa=climate["psychrometrics"]["vpd_kpa"],
            stock_a_b_dose_ml=stock_ml,
            acid_base_adjust_ml=acid_ml,
            actuator_commands_json=climate["actuator_commands"],
        )
        db.session.add(dose)
        db.session.commit()
        return dose.to_dict()

    @staticmethod
    def list_doses(user: User) -> list[dict]:
        query = HydroponicNutrientDose.query.order_by(HydroponicNutrientDose.id.desc())
        farm_ids = IotService._accessible_farm_ids(user)
        if farm_ids is not None:
            if not farm_ids:
                return []
            query = query.filter(HydroponicNutrientDose.farm_id.in_(farm_ids))
        return [d.to_dict() for d in query.limit(60).all()]
