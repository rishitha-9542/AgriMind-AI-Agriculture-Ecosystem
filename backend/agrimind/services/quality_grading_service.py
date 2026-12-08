"""Phase 6 Post-Harvest Grain Quality Assay Grading & Processing Recovery Service."""

from datetime import date
import hashlib
import json
import uuid

from agrimind.common.constants import ASSAY_STANDARDS, MILLING_PROCESS_TYPES
from agrimind.common.errors import ApiError
from agrimind.common.pagination import paginate_query
from agrimind.extensions import db
from agrimind.models.base import utcnow
from agrimind.models.farm import Farm
from agrimind.models.finance import FinanceTransaction
from agrimind.models.quality_grading import GrainQualityAssay, ProcessingBatchRun
from agrimind.models.warehouse_traceability import TraceabilityEvent, WarehouseStorageLot
from agrimind.services.audit_service import AuditService
from agrimind.services.farm_service import FarmService
from agrimind.services.iot_service import IotService
from agrimind.services.traceability_service import _hash_event


class QualityGradingService:
    """Computes AGMARK/FSSAI quality scores, updates lot custody hashes, and tracks milling recovery."""

    @staticmethod
    def _score_assay(
        *,
        moisture_pct: float,
        foreign_matter_pct: float,
        broken_grains_pct: float,
        weevil_damage_pct: float,
        aflatoxin_ppb: float,
    ) -> tuple[float, str, bool]:
        if aflatoxin_ppb > 30.0 or weevil_damage_pct > 6.0 or moisture_pct > 20.0:
            return 28.0, "Rejected", False

        penalty = (
            max(0.0, moisture_pct - 12.0) * 3.5
            + foreign_matter_pct * 8.0
            + broken_grains_pct * 2.5
            + weevil_damage_pct * 6.0
            + max(0.0, aflatoxin_ppb - 4.0) * 1.4
        )
        score = round(max(0.0, min(100.0, 100.0 - penalty)), 2)

        if score >= 90.0 and aflatoxin_ppb <= 5.0 and moisture_pct <= 13.0:
            return score, "Export Grade", True
        if score >= 78.0:
            return score, "Grade A", True
        if score >= 62.0:
            return score, "Grade B", True
        return score, "Fair Average Quality", True

    @staticmethod
    def list_assays(user, farm_id: int | None, page: int, per_page: int) -> dict:
        accessible = IotService._accessible_farm_ids(user)
        q = GrainQualityAssay.query
        if farm_id is not None:
            farm = db.session.get(Farm, farm_id)
            if not farm:
                raise ApiError("Farm not found.", status_code=404, code="NOT_FOUND")
            FarmService._ensure_farm_read_access(user, farm)
            q = q.filter(GrainQualityAssay.farm_id == farm_id)
        elif accessible is not None:
            q = q.filter(GrainQualityAssay.farm_id.in_(accessible)) if accessible else q.filter(False)
        q = q.order_by(GrainQualityAssay.id.desc())
        return paginate_query(q, lambda row: row.to_dict(), page, per_page)

    @staticmethod
    def record_assay(user, payload: dict) -> dict:
        farm_id = payload.get("farm_id")
        if not farm_id:
            raise ApiError("farm_id is required.", status_code=400, code="VALIDATION_ERROR")
        farm = db.session.get(Farm, int(farm_id))
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)

        lot = None
        if payload.get("lot_id"):
            lot = db.session.get(WarehouseStorageLot, int(payload["lot_id"]))
            if not lot or lot.farm_id != farm.id:
                raise ApiError("Referenced warehouse lot does not belong to this farm.", status_code=400, code="VALIDATION_ERROR")

        standard = str(payload.get("standard_body") or "AGMARK").strip()
        if standard not in ASSAY_STANDARDS:
            raise ApiError(f"Unsupported standard_body '{standard}'.", status_code=400, code="VALIDATION_ERROR")

        crop_name = str(payload.get("crop_name") or (lot.crop_name if lot else "")).strip()
        if not crop_name:
            raise ApiError("crop_name is required.", status_code=400, code="VALIDATION_ERROR")

        moisture = float(payload.get("moisture_pct", 12.0))
        foreign = float(payload.get("foreign_matter_pct", 0.5))
        broken = float(payload.get("broken_grains_pct", 1.5))
        weevil = float(payload.get("weevil_damage_pct", 0.0))
        aflatoxin = float(payload.get("aflatoxin_ppb", 2.0))
        protein = float(payload["protein_pct"]) if payload.get("protein_pct") is not None else None

        score, grade, passed = QualityGradingService._score_assay(
            moisture_pct=moisture,
            foreign_matter_pct=foreign,
            broken_grains_pct=broken,
            weevil_damage_pct=weevil,
            aflatoxin_ppb=aflatoxin,
        )
        assay_code = f"QAS-{uuid.uuid4().hex[:8].upper()}"
        cert_hash = hashlib.sha256(
            json.dumps(
                {
                    "assay_code": assay_code,
                    "farm_id": farm.id,
                    "crop_name": crop_name,
                    "computed_grade": grade,
                    "quality_index_score": score,
                    "passed": passed,
                },
                sort_keys=True,
            ).encode("utf-8")
        ).hexdigest()

        assay = GrainQualityAssay(
            farm_id=farm.id,
            lot_id=lot.id if lot else None,
            inspector_id=user.id,
            assay_code=assay_code,
            crop_name=crop_name[:80],
            standard_body=standard,
            moisture_pct=moisture,
            foreign_matter_pct=foreign,
            broken_grains_pct=broken,
            weevil_damage_pct=weevil,
            protein_pct=protein,
            aflatoxin_ppb=aflatoxin,
            computed_grade=grade,
            quality_index_score=score,
            passed_certification=passed,
            certificate_hash=cert_hash,
            notes=str(payload.get("notes") or "")[:400] or None,
        )
        db.session.add(assay)
        db.session.flush()

        # Append traceability event onto linked warehouse lot
        if lot:
            lot.moisture_pct = moisture
            last_event = lot.events[-1] if lot.events else None
            prev_hash = last_event.event_hash if last_event else lot.passport_hash
            now = utcnow()
            stage = "quality_assay_certified"
            evt_hash = _hash_event(lot.id, prev_hash, stage, lot.warehouse_name, now.isoformat())
            db.session.add(
                TraceabilityEvent(
                    lot_id=lot.id,
                    actor_id=user.id,
                    event_stage=stage,
                    location_name=lot.warehouse_name,
                    temperature_c=lot.current_temp_c,
                    notes=f"{standard} Assay {assay_code}: {grade} ({score}/100)",
                    previous_hash=prev_hash,
                    event_hash=evt_hash,
                    recorded_at=now,
                )
            )
            lot.passport_hash = evt_hash

        AuditService.log(
            "quality.assay_recorded",
            "grain_quality_assay",
            entity_id=str(assay.id),
            actor=user,
            details={"assay_code": assay_code, "computed_grade": grade, "passed": passed},
        )
        db.session.commit()
        return assay.to_dict()

    @staticmethod
    def record_processing_run(user, payload: dict) -> dict:
        farm_id = payload.get("farm_id")
        if not farm_id:
            raise ApiError("farm_id is required.", status_code=400, code="VALIDATION_ERROR")
        farm = db.session.get(Farm, int(farm_id))
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)

        process_type = str(payload.get("process_type") or "cleaned_graded").strip().lower()
        if process_type not in MILLING_PROCESS_TYPES:
            raise ApiError(f"Unsupported process_type '{process_type}'.", status_code=400, code="VALIDATION_ERROR")

        input_kg = float(payload.get("input_weight_kg") or 0)
        output_kg = float(payload.get("output_primary_kg") or 0)
        byproduct_kg = float(payload.get("byproduct_bran_husk_kg") or 0)
        if input_kg <= 0 or output_kg < 0 or byproduct_kg < 0 or (output_kg + byproduct_kg) > input_kg:
            raise ApiError(
                "Mass balance invalid: primary + byproduct cannot exceed input weight.",
                status_code=400,
                code="MASS_BALANCE_ERROR",
            )

        reject_kg = round(input_kg - output_kg - byproduct_kg, 2)
        recovery_pct = round((output_kg / input_kg) * 100.0, 2)
        cost_inr = float(payload.get("processing_cost_inr") or 0)
        processed_dt = date.fromisoformat(str(payload.get("processed_date") or utcnow().date().isoformat()))

        lot_id = int(payload["lot_id"]) if payload.get("lot_id") else None
        assay_id = int(payload["assay_id"]) if payload.get("assay_id") else None
        run_code = f"PRC-{uuid.uuid4().hex[:8].upper()}"

        run = ProcessingBatchRun(
            farm_id=farm.id,
            lot_id=lot_id,
            assay_id=assay_id,
            created_by_id=user.id,
            run_code=run_code,
            facility_name=str(payload.get("facility_name") or "FPO Grading & Milling Center")[:140],
            process_type=process_type,
            input_weight_kg=input_kg,
            output_primary_kg=output_kg,
            byproduct_bran_husk_kg=byproduct_kg,
            reject_loss_kg=reject_kg,
            recovery_yield_pct=recovery_pct,
            processing_cost_inr=cost_inr,
            processed_date=processed_dt,
            notes=str(payload.get("notes") or "")[:400] or None,
        )
        db.session.add(run)
        db.session.flush()

        finance_tx_id = None
        if payload.get("record_expense") and cost_inr > 0:
            tx = FinanceTransaction(
                farm_id=farm.id,
                recorded_by_id=user.id,
                ledger_code=f"FIN-PRC-{uuid.uuid4().hex[:8].upper()}",
                entry_type="expense",
                category="other",
                transaction_date=processed_dt,
                amount=cost_inr,
                payment_method="bank_transfer",
                counterparty=run.facility_name[:150],
                reference_no=run_code,
                description=f"Post-harvest {process_type} batch {run_code} ({output_kg:.1f}kg primary)",
            )
            db.session.add(tx)
            db.session.flush()
            finance_tx_id = tx.id

        AuditService.log(
            "quality.processing_run_recorded",
            "processing_batch_run",
            entity_id=str(run.id),
            actor=user,
            details={"run_code": run_code, "recovery_yield_pct": recovery_pct, "finance_tx_id": finance_tx_id},
        )
        db.session.commit()
        res = run.to_dict()
        res["finance_transaction_id"] = finance_tx_id
        return res

    @staticmethod
    def list_processing_runs(user, farm_id: int | None) -> list[dict]:
        accessible = IotService._accessible_farm_ids(user)
        q = ProcessingBatchRun.query
        if farm_id is not None:
            farm = db.session.get(Farm, farm_id)
            if not farm:
                raise ApiError("Farm not found.", status_code=404, code="NOT_FOUND")
            FarmService._ensure_farm_read_access(user, farm)
            q = q.filter(ProcessingBatchRun.farm_id == farm_id)
        elif accessible is not None:
            q = q.filter(ProcessingBatchRun.farm_id.in_(accessible)) if accessible else q.filter(False)
        return [r.to_dict() for r in q.order_by(ProcessingBatchRun.processed_date.desc(), ProcessingBatchRun.id.desc()).all()]
