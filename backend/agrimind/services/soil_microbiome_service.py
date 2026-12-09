"""Phase 10 Soil Microbiome, Biofertilizer & Compost Curing Service."""

from __future__ import annotations

from datetime import date
import uuid

from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.soil_microbiome import (
    BiofertilizerInoculationLog,
    CompostBatchCuring,
    SoilMicrobiomeAssay,
)
from agrimind.models.user import User
from agrimind.repositories.farm_repository import FarmRepository, PlotRepository
from agrimind.services.farm_service import FarmService
from agrimind.services.iot_service import IotService

STRAIN_N_FIX_KG_HA = {
    "rhizobium": 42.0,
    "azospirillum": 26.0,
    "azotobacter": 22.0,
    "psb_bacillus": 12.0,
    "vam_mycorrhiza": 15.0,
    "npk_consortium": 32.0,
}


class SoilMicrobiomeService:
    @staticmethod
    def record_assay(user: User, payload: dict) -> dict:
        plot = PlotRepository.get_by_id(payload["plot_id"])
        if not plot:
            raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
        FarmService._ensure_plot_write_access(user, plot.farm)

        mbc = float(payload["microbial_biomass_c_mg_kg"])
        resp = float(payload["soil_respiration_co2_ppm"])
        fb = float(payload["fungal_bacterial_ratio"])
        vam = float(payload.get("mycorrhiza_colonization_pct", 35.0))

        mbc_score = min(35.0, (mbc / 450.0) * 35.0)
        resp_score = min(25.0, (resp / 180.0) * 25.0)
        fb_score = 20.0 if 0.6 <= fb <= 1.6 else max(5.0, 20.0 - abs(fb - 1.0) * 12.0)
        vam_score = min(20.0, (vam / 60.0) * 20.0)
        total = round(mbc_score + resp_score + fb_score + vam_score, 2)
        tier = "regenerative_thriving" if total >= 75.0 else ("balanced_active" if total >= 50.0 else "depleted_inoculate")

        rec = SoilMicrobiomeAssay(
            farm_id=plot.farm_id,
            plot_id=plot.id,
            recorded_by_id=user.id,
            assay_code=f"MIC-{uuid.uuid4().hex[:6].upper()}",
            sample_date=payload.get("sample_date") or date.today(),
            microbial_biomass_c_mg_kg=mbc,
            soil_respiration_co2_ppm=resp,
            fungal_bacterial_ratio=fb,
            rhizobia_cfu_log10=float(payload.get("rhizobia_cfu_log10", 6.2)),
            mycorrhiza_colonization_pct=vam,
            biological_health_score=total,
            health_tier=tier,
        )
        db.session.add(rec)
        db.session.commit()
        return rec.to_dict()

    @staticmethod
    def list_assays(user: User) -> list[dict]:
        query = SoilMicrobiomeAssay.query.order_by(SoilMicrobiomeAssay.sample_date.desc(), SoilMicrobiomeAssay.id.desc())
        farm_ids = IotService._accessible_farm_ids(user)
        if farm_ids is not None:
            if not farm_ids:
                return []
            query = query.filter(SoilMicrobiomeAssay.farm_id.in_(farm_ids))
        return [a.to_dict() for a in query.limit(60).all()]

    @staticmethod
    def log_inoculation(user: User, payload: dict) -> dict:
        plot = PlotRepository.get_by_id(payload["plot_id"])
        if not plot:
            raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
        FarmService._ensure_plot_write_access(user, plot.farm)

        strain_key = payload["inoculant_strain"].strip().lower()
        n_fix = next((v for k, v in STRAIN_N_FIX_KG_HA.items() if k in strain_key), 24.0)
        rec = BiofertilizerInoculationLog(
            farm_id=plot.farm_id,
            plot_id=plot.id,
            applied_by_id=user.id,
            inoculant_strain=payload["inoculant_strain"].strip(),
            carrier_medium=payload.get("carrier_medium", "liquid_consortium"),
            application_method=payload.get("application_method", "seed_treatment"),
            dosage_ml_or_g_per_acre=float(payload["dosage_ml_or_g_per_acre"]),
            estimated_n_fixation_kg_ha=n_fix,
            applied_date=payload.get("applied_date") or date.today(),
        )
        db.session.add(rec)
        db.session.commit()
        return rec.to_dict()

    @staticmethod
    def list_inoculations(user: User) -> list[dict]:
        query = BiofertilizerInoculationLog.query.order_by(BiofertilizerInoculationLog.applied_date.desc())
        farm_ids = IotService._accessible_farm_ids(user)
        if farm_ids is not None:
            if not farm_ids:
                return []
            query = query.filter(BiofertilizerInoculationLog.farm_id.in_(farm_ids))
        return [i.to_dict() for i in query.limit(60).all()]

    @staticmethod
    def create_compost_batch(user: User, payload: dict) -> dict:
        farm = FarmRepository.get_by_id(payload["farm_id"])
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)

        cur_cn = float(payload.get("current_cn_ratio", 16.0))
        peak_t = float(payload.get("peak_core_temp_c", 58.0))
        thermo_days = int(payload.get("thermophilic_days", 5))
        # Pathogens & weed seeds neutralized at >=55C for >=3 days and C:N <= 20
        mature = cur_cn <= 20.0 and peak_t >= 55.0 and thermo_days >= 3
        status = "mature_pathogen_free" if mature else "curing"

        batch = CompostBatchCuring(
            farm_id=farm.id,
            managed_by_id=user.id,
            batch_code=f"CMP-{uuid.uuid4().hex[:6].upper()}",
            feedstock_blend=payload["feedstock_blend"].strip(),
            tonnes_input=float(payload["tonnes_input"]),
            initial_cn_ratio=float(payload.get("initial_cn_ratio", 32.0)),
            current_cn_ratio=cur_cn,
            peak_core_temp_c=peak_t,
            thermophilic_days=thermo_days,
            moisture_pct=float(payload.get("moisture_pct", 45.0)),
            maturity_status=status,
        )
        db.session.add(batch)
        db.session.commit()
        return batch.to_dict()

    @staticmethod
    def list_compost_batches(user: User) -> list[dict]:
        query = CompostBatchCuring.query.order_by(CompostBatchCuring.id.desc())
        farm_ids = IotService._accessible_farm_ids(user)
        if farm_ids is not None:
            if not farm_ids:
                return []
            query = query.filter(CompostBatchCuring.farm_id.in_(farm_ids))
        return [c.to_dict() for c in query.all()]
