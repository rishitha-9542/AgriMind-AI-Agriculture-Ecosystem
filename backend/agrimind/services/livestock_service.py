"""Phase 8 Dairy, Livestock & Integrated Mixed-Farming Service."""

from __future__ import annotations

import uuid

from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.finance import FinanceTransaction
from agrimind.models.livestock import FeedRationPlan, LivestockHerd, MilkYieldLog, VeterinaryHealthEvent
from agrimind.models.user import User
from agrimind.repositories.farm_repository import FarmRepository
from agrimind.services.audit_service import AuditService
from agrimind.services.farm_service import FarmService
from agrimind.services.iot_service import IotService


class LivestockService:
    @staticmethod
    def list_herds(user: User, farm_id: int | None = None) -> list[dict]:
        query = LivestockHerd.query.order_by(LivestockHerd.id.desc())
        if farm_id is not None:
            farm = FarmRepository.get_by_id(farm_id)
            if not farm:
                raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
            FarmService._ensure_farm_read_access(user, farm)
            query = query.filter(LivestockHerd.farm_id == farm_id)
        else:
            farm_ids = IotService._accessible_farm_ids(user)
            if farm_ids is not None:
                if not farm_ids:
                    return []
                query = query.filter(LivestockHerd.farm_id.in_(farm_ids))
        return [h.to_dict() for h in query.all()]

    @staticmethod
    def create_herd(user: User, payload: dict) -> dict:
        farm = FarmRepository.get_by_id(payload["farm_id"])
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)

        if payload["lactating_count"] > payload["head_count"]:
            raise ApiError("lactating_count cannot exceed head_count.", status_code=400, code="INVALID_HERD_COUNTS")

        herd = LivestockHerd(
            farm_id=farm.id,
            managed_by_id=user.id,
            herd_code=f"HRD-{uuid.uuid4().hex[:6].upper()}",
            species=payload["species"],
            breed=payload["breed"].strip(),
            head_count=payload["head_count"],
            lactating_count=payload["lactating_count"],
            avg_body_weight_kg=payload["avg_body_weight_kg"],
            housing_system=payload["housing_system"],
        )
        db.session.add(herd)
        db.session.flush()
        AuditService.log(
            action="livestock.herd_created",
            entity_type="livestock_herd",
            entity_id=herd.id,
            actor=user,
            details={"herd_code": herd.herd_code, "species": herd.species, "head_count": herd.head_count},
        )
        db.session.commit()
        return herd.to_dict()

    @staticmethod
    def log_milk_yield(user: User, payload: dict) -> dict:
        herd = db.session.get(LivestockHerd, payload["herd_id"])
        if not herd:
            raise ApiError("Livestock herd not found.", status_code=404, code="HERD_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, herd.farm)

        liters = float(payload["liters_produced"])
        fat = float(payload["fat_pct"])
        snf = float(payload["snf_pct"])
        # Quality-based milk pricing (fat & SNF solids formula when explicit rate not provided)
        rate = float(payload["rate_per_liter_inr"]) if payload.get("rate_per_liter_inr") else round(24.0 + fat * 3.8 + snf * 0.9, 2)
        gross_rev = round(liters * rate, 2)
        # Integrated mixed-farming byproduct: ~18 kg raw dung -> ~6 kg dry compost per adult bovine/day
        manure_compost_kg = round(herd.head_count * 6.0, 2) if herd.species in ("cattle", "buffalo") else round(herd.head_count * 0.8, 2)

        log = MilkYieldLog(
            herd_id=herd.id,
            farm_id=herd.farm_id,
            recorded_by_id=user.id,
            log_date=payload["log_date"],
            shift=payload["shift"],
            liters_produced=liters,
            fat_pct=fat,
            snf_pct=snf,
            rate_per_liter_inr=rate,
            gross_revenue_inr=gross_rev,
            manure_compost_kg=manure_compost_kg,
        )
        db.session.add(log)
        if gross_rev > 0:
            db.session.add(
                FinanceTransaction(
                    farm_id=herd.farm_id,
                    recorded_by_id=user.id,
                    entry_type="income",
                    category="other",
                    amount=gross_rev,
                    transaction_date=payload["log_date"],
                    counterparty="Dairy Collection Center",
                    reference_code=f"MILK-{herd.herd_code}",
                    notes=f"Milk yield {liters}L @ {fat}% Fat / {snf}% SNF",
                )
            )
        db.session.flush()
        AuditService.log(
            action="livestock.milk_logged",
            entity_type="milk_yield_log",
            entity_id=log.id,
            actor=user,
            details={"herd_id": herd.id, "liters": liters, "gross_revenue_inr": gross_rev},
        )
        db.session.commit()
        return log.to_dict()

    @staticmethod
    def list_milk_logs(user: User, herd_id: int | None = None) -> list[dict]:
        query = MilkYieldLog.query.order_by(MilkYieldLog.log_date.desc(), MilkYieldLog.id.desc())
        if herd_id is not None:
            herd = db.session.get(LivestockHerd, herd_id)
            if not herd:
                raise ApiError("Livestock herd not found.", status_code=404, code="HERD_NOT_FOUND")
            FarmService._ensure_farm_read_access(user, herd.farm)
            query = query.filter(MilkYieldLog.herd_id == herd_id)
        else:
            farm_ids = IotService._accessible_farm_ids(user)
            if farm_ids is not None:
                if not farm_ids:
                    return []
                query = query.filter(MilkYieldLog.farm_id.in_(farm_ids))
        return [m.to_dict() for m in query.limit(60).all()]

    @staticmethod
    def log_vet_event(user: User, payload: dict) -> dict:
        herd = db.session.get(LivestockHerd, payload["herd_id"])
        if not herd:
            raise ApiError("Livestock herd not found.", status_code=404, code="HERD_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, herd.farm)

        ev = VeterinaryHealthEvent(
            herd_id=herd.id,
            farm_id=herd.farm_id,
            recorded_by_id=user.id,
            event_type=payload["event_type"],
            protocol_name=payload["protocol_name"].strip(),
            event_date=payload["event_date"],
            next_due_date=payload.get("next_due_date"),
            animals_treated=payload["animals_treated"],
            withdrawal_days=payload["withdrawal_days"],
            cost_inr=payload["cost_inr"],
            notes=payload.get("notes"),
        )
        db.session.add(ev)
        db.session.flush()
        AuditService.log(
            action="livestock.vet_event_logged",
            entity_type="veterinary_health_event",
            entity_id=ev.id,
            actor=user,
            details={"herd_id": herd.id, "protocol": ev.protocol_name, "event_type": ev.event_type},
        )
        db.session.commit()
        return ev.to_dict()

    @staticmethod
    def list_vet_events(user: User, herd_id: int | None = None) -> list[dict]:
        query = VeterinaryHealthEvent.query.order_by(VeterinaryHealthEvent.event_date.desc())
        if herd_id is not None:
            herd = db.session.get(LivestockHerd, herd_id)
            if not herd:
                raise ApiError("Livestock herd not found.", status_code=404, code="HERD_NOT_FOUND")
            FarmService._ensure_farm_read_access(user, herd.farm)
            query = query.filter(VeterinaryHealthEvent.herd_id == herd_id)
        else:
            farm_ids = IotService._accessible_farm_ids(user)
            if farm_ids is not None:
                if not farm_ids:
                    return []
                query = query.filter(VeterinaryHealthEvent.farm_id.in_(farm_ids))
        return [e.to_dict() for e in query.limit(50).all()]

    @staticmethod
    def compute_and_save_ration(user: User, payload: dict) -> dict:
        herd = db.session.get(LivestockHerd, payload["herd_id"])
        if not herd:
            raise ApiError("Livestock herd not found.", status_code=404, code="HERD_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, herd.farm)

        gf = float(payload["green_fodder_kg_head"])
        df = float(payload["dry_fodder_kg_head"])
        conc = float(payload["concentrate_kg_head"])
        min_g = float(payload["mineral_mix_g_head"])

        # Standard DM% and Crude Protein (g/kg DM): Green 22% DM (110g CP), Dry 90% DM (45g CP), Conc 88% DM (200g CP)
        dmi = round(gf * 0.22 + df * 0.90 + conc * 0.88, 2)
        cp_g = round((gf * 0.22 * 110.0) + (df * 0.90 * 45.0) + (conc * 0.88 * 200.0), 1)
        target_dmi = float(herd.avg_body_weight_kg) * 0.025
        cost_head = gf * 2.4 + df * 5.2 + conc * 26.0 + (min_g / 1000.0) * 95.0
        herd_cost = round(cost_head * herd.head_count, 2)

        if dmi < target_dmi * 0.82:
            status = "underfed_energy_deficit"
        elif cp_g < 750.0 and herd.lactating_count > 0:
            status = "protein_low_for_lactation"
        else:
            status = "balanced"

        plan = FeedRationPlan(
            herd_id=herd.id,
            farm_id=herd.farm_id,
            created_by_id=user.id,
            green_fodder_kg_head=gf,
            dry_fodder_kg_head=df,
            concentrate_kg_head=conc,
            mineral_mix_g_head=min_g,
            dry_matter_intake_kg=dmi,
            crude_protein_g=cp_g,
            daily_herd_feed_cost_inr=herd_cost,
            ration_status=status,
        )
        db.session.add(plan)
        db.session.commit()
        return plan.to_dict()

    @staticmethod
    def list_rations(user: User, herd_id: int | None = None) -> list[dict]:
        query = FeedRationPlan.query.order_by(FeedRationPlan.id.desc())
        if herd_id is not None:
            herd = db.session.get(LivestockHerd, herd_id)
            if not herd:
                raise ApiError("Livestock herd not found.", status_code=404, code="HERD_NOT_FOUND")
            FarmService._ensure_farm_read_access(user, herd.farm)
            query = query.filter(FeedRationPlan.herd_id == herd_id)
        else:
            farm_ids = IotService._accessible_farm_ids(user)
            if farm_ids is not None:
                if not farm_ids:
                    return []
                query = query.filter(FeedRationPlan.farm_id.in_(farm_ids))
        return [r.to_dict() for r in query.limit(40).all()]
