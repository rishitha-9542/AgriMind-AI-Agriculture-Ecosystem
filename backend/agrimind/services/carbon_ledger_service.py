"""Phase 6 Regenerative Agriculture Carbon Practice & Credit Registry Service."""

from datetime import date
import hashlib
import json
from pathlib import Path
import sys
import uuid

from agrimind.common.constants import CARBON_PRACTICE_TYPES
from agrimind.common.errors import ApiError
from agrimind.common.pagination import paginate_query
from agrimind.extensions import db
from agrimind.models.base import utcnow
from agrimind.models.carbon_ledger import CarbonCreditBatch, CarbonPracticeLog
from agrimind.models.farm import Farm, FarmPlot
from agrimind.models.finance import FinanceTransaction
from agrimind.models.soil import SoilTest
from agrimind.services.audit_service import AuditService
from agrimind.services.farm_service import FarmService
from agrimind.services.iot_service import IotService

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.inference.carbon_estimator import (  # noqa: E402
    DEFAULT_CREDIT_PRICE_INR,
    compute_regenerative_scorecard,
    estimate_practice_impact,
)


class CarbonLedgerService:
    """Tracks regenerative practices, IPCC abatement calculations, credit minting, and retirements."""

    @staticmethod
    def _latest_soc_pct(farm_id: int, plot_id: int | None) -> float | None:
        q = SoilTest.query.filter_by(farm_id=farm_id)
        if plot_id:
            q = q.filter_by(plot_id=plot_id)
        latest = q.order_by(SoilTest.sample_date.desc(), SoilTest.id.desc()).first()
        if latest and latest.organic_carbon_pct is not None:
            return float(latest.organic_carbon_pct)
        return None

    @staticmethod
    def _compute_certificate_hash(payload: dict) -> str:
        canonical = json.dumps(payload, sort_keys=True, default=str)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    @staticmethod
    def list_practices(user, farm_id: int | None, page: int, per_page: int) -> dict:
        accessible = IotService._accessible_farm_ids(user)
        q = CarbonPracticeLog.query
        if farm_id is not None:
            farm = db.session.get(Farm, farm_id)
            if not farm:
                raise ApiError("Farm not found.", status_code=404, code="NOT_FOUND")
            FarmService._ensure_farm_read_access(user, farm)
            q = q.filter(CarbonPracticeLog.farm_id == farm_id)
        elif accessible is not None:
            q = q.filter(CarbonPracticeLog.farm_id.in_(accessible)) if accessible else q.filter(False)
        q = q.order_by(CarbonPracticeLog.start_date.desc(), CarbonPracticeLog.id.desc())
        return paginate_query(q, lambda row: row.to_dict(), page, per_page)

    @staticmethod
    def log_practice(user, payload: dict) -> dict:
        farm_id = payload.get("farm_id")
        if not farm_id:
            raise ApiError("farm_id is required.", status_code=400, code="VALIDATION_ERROR")
        farm = db.session.get(Farm, int(farm_id))
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)

        plot = None
        if payload.get("plot_id"):
            plot = db.session.get(FarmPlot, int(payload["plot_id"]))
            if not plot or plot.farm_id != farm.id:
                raise ApiError("Referenced plot does not belong to this farm.", status_code=400, code="VALIDATION_ERROR")

        practice_type = str(payload.get("practice_type") or "").strip().lower()
        if practice_type not in CARBON_PRACTICE_TYPES:
            raise ApiError(f"Unsupported practice_type '{practice_type}'.", status_code=400, code="VALIDATION_ERROR")

        area_acres = float(payload.get("area_acres") or (float(plot.area_acres) if plot else float(farm.total_area_acres)))
        if area_acres <= 0:
            raise ApiError("area_acres must be positive.", status_code=400, code="VALIDATION_ERROR")
        duration_months = int(payload.get("duration_months") or 12)
        if duration_months < 1 or duration_months > 120:
            raise ApiError("duration_months must be between 1 and 120.", status_code=400, code="VALIDATION_ERROR")

        start_date_val = date.fromisoformat(str(payload.get("start_date") or utcnow().date().isoformat()))
        baseline_soc = (
            float(payload["baseline_soc_pct"])
            if payload.get("baseline_soc_pct") is not None
            else CarbonLedgerService._latest_soc_pct(farm.id, plot.id if plot else None)
        )
        soil_type = str(payload.get("soil_type") or (plot.soil_type if plot else "Loamy"))

        est = estimate_practice_impact(
            practice_type,
            area_acres,
            duration_months,
            soil_type=soil_type,
            baseline_soc_pct=baseline_soc,
        )

        record = CarbonPracticeLog(
            farm_id=farm.id,
            plot_id=plot.id if plot else None,
            recorded_by_id=user.id,
            practice_type=practice_type,
            start_date=start_date_val,
            duration_months=duration_months,
            area_acres=area_acres,
            baseline_soc_pct=baseline_soc,
            projected_soc_delta_pct=est["projected_soc_delta_pct"],
            gross_co2e_tonnes=est["gross_co2e_tonnes"],
            net_verified_tonnes=est["net_verified_tonnes"],
            estimated_value_inr=est["estimated_value_inr"],
            verification_status="logged",
            evidence_notes=str(payload.get("evidence_notes") or "")[:1000] or None,
            calculation_meta_json=est,
        )
        db.session.add(record)
        db.session.flush()
        AuditService.log(
            "sustainability.carbon_practice_logged",
            "carbon_practice_log",
            entity_id=str(record.id),
            actor=user,
            details={"farm_id": farm.id, "practice_type": practice_type, "net_verified_tonnes": est["net_verified_tonnes"]},
        )
        db.session.commit()
        return record.to_dict()

    @staticmethod
    def verify_practice(user, log_id: int, notes: str | None = None) -> dict:
        record = db.session.get(CarbonPracticeLog, log_id)
        if not record:
            raise ApiError("Carbon practice log not found.", status_code=404, code="NOT_FOUND")
        FarmService._ensure_farm_write_access(user, record.farm)
        if record.verification_status == "credited":
            raise ApiError("Practice log already minted into a carbon credit batch.", status_code=409, code="ALREADY_CREDITED")
        record.verification_status = "field_verified"
        record.verified_by_id = user.id
        if notes:
            record.evidence_notes = f"{record.evidence_notes or ''} [Verified: {notes}]".strip()
        AuditService.log(
            "sustainability.carbon_practice_verified",
            "carbon_practice_log",
            entity_id=str(record.id),
            actor=user,
        )
        db.session.commit()
        return record.to_dict()

    @staticmethod
    def mint_credit_batch(user, payload: dict) -> dict:
        farm_id = payload.get("farm_id")
        if not farm_id:
            raise ApiError("farm_id is required.", status_code=400, code="VALIDATION_ERROR")
        farm = db.session.get(Farm, int(farm_id))
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)

        log_ids = payload.get("practice_log_ids")
        q = CarbonPracticeLog.query.filter(
            CarbonPracticeLog.farm_id == farm.id,
            CarbonPracticeLog.verification_status.in_(["logged", "field_verified"]),
        )
        if isinstance(log_ids, list) and log_ids:
            q = q.filter(CarbonPracticeLog.id.in_([int(x) for x in log_ids]))
        eligible = q.order_by(CarbonPracticeLog.id.asc()).all()
        if not eligible:
            raise ApiError("No uncredited regenerative practice logs eligible for minting.", status_code=400, code="NO_ELIGIBLE_LOGS")

        gross_total = round(sum(float(item.gross_co2e_tonnes) for item in eligible), 4)
        net_total = round(sum(float(item.net_verified_tonnes) for item in eligible), 4)
        buffer_total = round(gross_total - net_total, 4)
        unit_price = float(payload.get("unit_price_inr") or DEFAULT_CREDIT_PRICE_INR)
        vintage_year = int(payload.get("vintage_year") or utcnow().year)
        registry = str(payload.get("registry_standard") or "Verra-VM0042")[:60]
        serial = f"AGM-CRB-{vintage_year}-{uuid.uuid4().hex[:8].upper()}"

        cert_payload = {
            "serial_number": serial,
            "farm_id": farm.id,
            "vintage_year": vintage_year,
            "registry_standard": registry,
            "net_credits_tco2e": net_total,
            "source_log_ids": [row.id for row in eligible],
        }
        batch = CarbonCreditBatch(
            farm_id=farm.id,
            issued_by_id=user.id,
            serial_number=serial,
            registry_standard=registry,
            vintage_year=vintage_year,
            gross_tonnes=gross_total,
            buffer_pool_tonnes=buffer_total,
            net_credits_tco2e=net_total,
            unit_price_inr=unit_price,
            status="minted",
            certificate_hash=CarbonLedgerService._compute_certificate_hash(cert_payload),
            source_log_ids_json=[row.id for row in eligible],
        )
        for row in eligible:
            row.verification_status = "credited"
        db.session.add(batch)
        db.session.flush()
        AuditService.log(
            "sustainability.carbon_batch_minted",
            "carbon_credit_batch",
            entity_id=str(batch.id),
            actor=user,
            details={"serial_number": serial, "net_credits_tco2e": net_total, "logs_count": len(eligible)},
        )
        db.session.commit()
        return batch.to_dict()

    @staticmethod
    def retire_credit_batch(user, batch_id: int, payload: dict) -> dict:
        batch = db.session.get(CarbonCreditBatch, batch_id)
        if not batch:
            raise ApiError("Carbon credit batch not found.", status_code=404, code="NOT_FOUND")
        FarmService._ensure_farm_write_access(user, batch.farm)
        if batch.status == "retired":
            raise ApiError("Carbon credit batch has already been retired.", status_code=409, code="ALREADY_RETIRED")

        buyer = str(payload.get("buyer_entity") or "").strip()
        if not buyer:
            raise ApiError("buyer_entity is required to retire carbon credits.", status_code=400, code="VALIDATION_ERROR")

        batch.status = "retired"
        batch.buyer_entity = buyer[:160]
        batch.retired_at = utcnow()
        finance_tx_id = None

        if payload.get("record_revenue", True):
            amount = round(float(batch.net_credits_tco2e) * float(batch.unit_price_inr), 2)
            tx = FinanceTransaction(
                farm_id=batch.farm_id,
                recorded_by_id=user.id,
                ledger_code=f"FIN-CRB-{uuid.uuid4().hex[:8].upper()}",
                entry_type="income",
                category="subsidy",
                amount=amount,
                transaction_date=utcnow().date(),
                payment_method="bank_transfer",
                counterparty=buyer[:150],
                reference_no=batch.serial_number[:100],
                description=f"Carbon credit batch retirement {batch.serial_number} ({float(batch.net_credits_tco2e):.2f} tCO2e)",
            )
            db.session.add(tx)
            db.session.flush()
            finance_tx_id = tx.id

        AuditService.log(
            "sustainability.carbon_batch_retired",
            "carbon_credit_batch",
            entity_id=str(batch.id),
            actor=user,
            details={"buyer_entity": buyer, "finance_tx_id": finance_tx_id},
        )
        db.session.commit()
        res = batch.to_dict()
        res["finance_transaction_id"] = finance_tx_id
        return res

    @staticmethod
    def list_batches(user, farm_id: int | None) -> list[dict]:
        accessible = IotService._accessible_farm_ids(user)
        q = CarbonCreditBatch.query
        if farm_id is not None:
            farm = db.session.get(Farm, farm_id)
            if not farm:
                raise ApiError("Farm not found.", status_code=404, code="NOT_FOUND")
            FarmService._ensure_farm_read_access(user, farm)
            q = q.filter(CarbonCreditBatch.farm_id == farm_id)
        elif accessible is not None:
            q = q.filter(CarbonCreditBatch.farm_id.in_(accessible)) if accessible else q.filter(False)
        return [b.to_dict() for b in q.order_by(CarbonCreditBatch.id.desc()).all()]

    @staticmethod
    def get_farm_scorecard(user, farm_id: int) -> dict:
        farm = db.session.get(Farm, farm_id)
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="NOT_FOUND")
        FarmService._ensure_farm_read_access(user, farm)
        practices = [p.to_dict() for p in CarbonPracticeLog.query.filter_by(farm_id=farm.id).all()]
        latest_soc = CarbonLedgerService._latest_soc_pct(farm.id, None)
        scorecard = compute_regenerative_scorecard(practices, latest_soc_pct=latest_soc)
        scorecard["farm_id"] = farm.id
        scorecard["farm_name"] = farm.name
        return scorecard

    @staticmethod
    def list_transfers(user, farm_id: int | None = None, batch_id: int | None = None) -> list[dict]:
        from agrimind.models.carbon_transfer import CarbonCreditTransfer

        accessible = IotService._accessible_farm_ids(user)
        q = CarbonCreditTransfer.query
        if farm_id is not None:
            farm = db.session.get(Farm, farm_id)
            if not farm:
                raise ApiError("Farm not found.", status_code=404, code="NOT_FOUND")
            FarmService._ensure_farm_read_access(user, farm)
            q = q.filter(CarbonCreditTransfer.farm_id == farm_id)
        elif accessible is not None:
            q = q.filter(CarbonCreditTransfer.farm_id.in_(accessible)) if accessible else q.filter(False)
        if batch_id is not None:
            q = q.filter(CarbonCreditTransfer.batch_id == int(batch_id))
        return [row.to_dict() for row in q.order_by(CarbonCreditTransfer.transferred_at.desc()).all()]

    @staticmethod
    def allocate_credit_tranche(user, batch_id: int, payload: dict) -> dict:
        from agrimind.models.carbon_transfer import CarbonCreditTransfer

        batch = db.session.get(CarbonCreditBatch, batch_id)
        if not batch:
            raise ApiError("Carbon credit batch not found.", status_code=404, code="NOT_FOUND")
        FarmService._ensure_farm_write_access(user, batch.farm)
        if batch.status == "retired":
            raise ApiError("Carbon credit batch has already been fully retired.", status_code=409, code="ALREADY_RETIRED")

        buyer = str(payload.get("buyer_entity") or "").strip()
        if not buyer:
            raise ApiError("buyer_entity is required to allocate credits.", status_code=400, code="VALIDATION_ERROR")

        prior_transfers = CarbonCreditTransfer.query.filter_by(batch_id=batch.id).all()
        already_allocated = round(sum(float(t.tonnes_transferred) for t in prior_transfers), 4)
        remaining = round(float(batch.net_credits_tco2e) - already_allocated, 4)

        tonnes = float(payload.get("tonnes_transferred") or 0.0)
        if tonnes <= 0:
            raise ApiError("tonnes_transferred must be positive.", status_code=400, code="VALIDATION_ERROR")
        if tonnes > remaining + 1e-6:
            raise ApiError(
                f"Requested {tonnes} tCO2e exceeds remaining unallocated credits ({remaining} tCO2e).",
                status_code=400,
                code="EXCEEDS_AVAILABLE_CREDITS",
            )

        unit_price = float(payload.get("unit_price_inr") or batch.unit_price_inr or DEFAULT_CREDIT_PRICE_INR)
        consideration = round(tonnes * unit_price, 2)
        transfer_code = f"CRBX-{uuid.uuid4().hex[:8].upper()}"
        now = utcnow()
        cert_hash = CarbonLedgerService._compute_certificate_hash(
            {
                "transfer_code": transfer_code,
                "serial_number": batch.serial_number,
                "buyer_entity": buyer,
                "tonnes": round(tonnes, 4),
                "transferred_at": now.isoformat(),
            }
        )

        finance_tx_id = None
        if payload.get("record_revenue", True):
            tx = FinanceTransaction(
                farm_id=batch.farm_id,
                recorded_by_id=user.id,
                ledger_code=f"FIN-CRBX-{uuid.uuid4().hex[:6].upper()}",
                entry_type="income",
                category="subsidy",
                amount=consideration,
                transaction_date=now.date(),
                payment_method="bank_transfer",
                counterparty=buyer[:150],
                reference_no=transfer_code,
                description=f"Carbon credit tranche {transfer_code} from {batch.serial_number} ({tonnes:.2f} tCO2e)",
            )
            db.session.add(tx)
            db.session.flush()
            finance_tx_id = tx.id

        transfer = CarbonCreditTransfer(
            batch_id=batch.id,
            farm_id=batch.farm_id,
            executed_by_id=user.id,
            transfer_code=transfer_code,
            buyer_entity=buyer[:160],
            tonnes_transferred=round(tonnes, 4),
            unit_price_inr=round(unit_price, 2),
            total_consideration_inr=consideration,
            registry_certificate_hash=cert_hash,
            finance_tx_id=finance_tx_id,
            transferred_at=now,
        )
        db.session.add(transfer)

        remaining_after = round(remaining - tonnes, 4)
        if remaining_after <= 0.0001:
            batch.status = "retired"
            batch.buyer_entity = buyer[:160]
            batch.retired_at = now
        else:
            batch.status = "partially_allocated"

        db.session.flush()
        AuditService.log(
            "sustainability.carbon_tranche_allocated",
            "carbon_credit_transfer",
            entity_id=str(transfer.id),
            actor=user,
            details={
                "transfer_code": transfer_code,
                "buyer_entity": buyer,
                "tonnes_transferred": round(tonnes, 4),
                "remaining_after": max(0.0, remaining_after),
            },
        )
        db.session.commit()
        res = transfer.to_dict()
        res["remaining_batch_tco2e"] = max(0.0, remaining_after)
        res["batch_status"] = batch.status
        return res
