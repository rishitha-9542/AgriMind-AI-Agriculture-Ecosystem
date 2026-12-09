"""Phase 10 Watershed Conservation & Agroforestry Service."""

from __future__ import annotations

import uuid

from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.user import User
from agrimind.models.watershed import AgroforestryTreeStand, WatershedStructure
from agrimind.repositories.farm_repository import FarmRepository
from agrimind.services.farm_service import FarmService
from agrimind.services.iot_service import IotService


class WatershedService:
    @staticmethod
    def create_structure(user: User, payload: dict) -> dict:
        farm = FarmRepository.get_by_id(payload["farm_id"])
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)
        cap = max(10.0, float(payload["capacity_m3"]))
        cur = max(0.0, min(cap, float(payload.get("current_storage_m3", cap * 0.5))))
        st = WatershedStructure(
            farm_id=farm.id,
            created_by_id=user.id,
            structure_code=f"WSH-{uuid.uuid4().hex[:6].upper()}",
            structure_type=payload.get("structure_type", "farm_pond"),
            capacity_m3=cap,
            current_storage_m3=cur,
            catchment_area_ha=float(payload.get("catchment_area_ha", 2.0)),
            lined_geomembrane=bool(payload.get("lined_geomembrane", True)),
        )
        db.session.add(st)
        db.session.commit()
        return st.to_dict()

    @staticmethod
    def update_storage(user: User, structure_id: int, rainfall_mm: float, runoff_coeff: float = 0.25) -> dict:
        st = db.session.get(WatershedStructure, structure_id)
        if not st:
            raise ApiError("Watershed structure not found.", status_code=404, code="STRUCTURE_NOT_FOUND")
        farm = FarmRepository.get_by_id(st.farm_id)
        FarmService._ensure_farm_write_access(user, farm)
        harvested_m3 = float(st.catchment_area_ha) * 10.0 * max(0.0, float(rainfall_mm)) * max(0.05, min(0.85, runoff_coeff))
        st.current_storage_m3 = round(min(float(st.capacity_m3), float(st.current_storage_m3) + harvested_m3), 2)
        db.session.commit()
        return {"harvested_m3": round(harvested_m3, 2), "structure": st.to_dict()}

    @staticmethod
    def list_structures(user: User) -> list[dict]:
        query = WatershedStructure.query.order_by(WatershedStructure.id.desc())
        farm_ids = IotService._accessible_farm_ids(user)
        if farm_ids is not None:
            if not farm_ids:
                return []
            query = query.filter(WatershedStructure.farm_id.in_(farm_ids))
        return [s.to_dict() for s in query.all()]

    @staticmethod
    def register_tree_stand(user: User, payload: dict) -> dict:
        farm = FarmRepository.get_by_id(payload["farm_id"])
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)

        count = max(1, int(payload["tree_count"]))
        surv = max(10.0, min(100.0, float(payload.get("survival_pct", 90.0))))
        # Average IPCC agroforestry tree sequesters ~21.7 kg CO2/tree/yr at maturity
        annual_co2 = round((count * (surv / 100.0) * 21.7) / 1000.0, 3)
        stand = AgroforestryTreeStand(
            farm_id=farm.id,
            recorded_by_id=user.id,
            species_name=payload["species_name"].strip(),
            planting_pattern=payload.get("planting_pattern", "boundary_shelterbelt"),
            tree_count=count,
            age_years=float(payload.get("age_years", 2.0)),
            survival_pct=surv,
            annual_co2_sequestration_tonnes=annual_co2,
        )
        db.session.add(stand)
        db.session.commit()
        return stand.to_dict()

    @staticmethod
    def list_tree_stands(user: User) -> list[dict]:
        query = AgroforestryTreeStand.query.order_by(AgroforestryTreeStand.id.desc())
        farm_ids = IotService._accessible_farm_ids(user)
        if farm_ids is not None:
            if not farm_ids:
                return []
            query = query.filter(AgroforestryTreeStand.farm_id.in_(farm_ids))
        return [t.to_dict() for t in query.all()]
