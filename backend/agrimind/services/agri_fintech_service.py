"""Phase 9 Agri-Fintech e-NWR Pledge Financing & Mark-to-Market LTV Service."""

from __future__ import annotations

from datetime import date, timedelta
import uuid

from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.agri_fintech import (
    CropInputCreditLine,
    ElectronicWarehouseReceipt,
    PledgeLoanDrawdown,
)
from agrimind.models.finance import FinanceTransaction
from agrimind.models.user import User
from agrimind.repositories.farm_repository import FarmRepository
from agrimind.services.audit_service import AuditService
from agrimind.services.farm_service import FarmService
from agrimind.services.iot_service import IotService

MAX_PLEDGE_LTV_PCT = 75.0
MARGIN_CALL_LTV_PCT = 82.0


class AgriFintechService:
    @staticmethod
    def issue_enwr(user: User, payload: dict) -> dict:
        farm = FarmRepository.get_by_id(payload["farm_id"])
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)

        qty = float(payload["quantity_quintals"])
        price = float(payload["benchmark_price_inr_qtl"])
        if qty <= 0 or price <= 0:
            raise ApiError("quantity_quintals and benchmark_price_inr_qtl must be positive.", status_code=400, code="INVALID_VALUE")
        val = round(qty * price, 2)

        enwr = ElectronicWarehouseReceipt(
            farm_id=farm.id,
            issued_to_id=user.id,
            enwr_number=f"ENWR-{uuid.uuid4().hex[:8].upper()}",
            commodity=payload["commodity"].strip(),
            quality_grade=payload.get("quality_grade", "Grade A"),
            quantity_quintals=qty,
            benchmark_price_inr_qtl=price,
            market_valuation_inr=val,
            warehouse_name=payload["warehouse_name"].strip(),
            expiry_date=date.today() + timedelta(days=int(payload.get("validity_days", 180))),
        )
        db.session.add(enwr)
        db.session.commit()
        return enwr.to_dict()

    @staticmethod
    def list_enwrs(user: User) -> list[dict]:
        query = ElectronicWarehouseReceipt.query.order_by(ElectronicWarehouseReceipt.id.desc())
        farm_ids = IotService._accessible_farm_ids(user)
        if farm_ids is not None:
            if not farm_ids:
                return []
            query = query.filter(ElectronicWarehouseReceipt.farm_id.in_(farm_ids))
        return [e.to_dict() for e in query.all()]

    @staticmethod
    def create_pledge_loan(user: User, enwr_id: int, payload: dict) -> dict:
        enwr = db.session.get(ElectronicWarehouseReceipt, enwr_id)
        if not enwr:
            raise ApiError("e-NWR receipt not found.", status_code=404, code="ENWR_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, enwr.farm)
        if enwr.pledge_status == "pledged":
            raise ApiError("e-NWR is already pledged as collateral.", status_code=409, code="ALREADY_PLEDGED")

        principal = float(payload["principal_inr"])
        val = float(enwr.market_valuation_inr)
        ltv = round((principal / max(1.0, val)) * 100.0, 2)
        if ltv > MAX_PLEDGE_LTV_PCT:
            raise ApiError(f"Requested LTV ({ltv}%) exceeds regulatory cap of {MAX_PLEDGE_LTV_PCT}%.", status_code=400, code="LTV_CAP_EXCEEDED")

        loan = PledgeLoanDrawdown(
            enwr_id=enwr.id,
            farm_id=enwr.farm_id,
            borrower_id=user.id,
            loan_account_no=f"PLG-{uuid.uuid4().hex[:7].upper()}",
            lender_name=payload.get("lender_name", "AgriMind Cooperative Bank"),
            principal_inr=principal,
            outstanding_inr=principal,
            interest_rate_pct=float(payload.get("interest_rate_pct", 7.0)),
            current_ltv_pct=ltv,
            margin_call_triggered=False,
        )
        enwr.pledge_status = "pledged"
        db.session.add(loan)
        db.session.add(
            FinanceTransaction(
                farm_id=enwr.farm_id,
                recorded_by_id=user.id,
                entry_type="income",
                category="other",
                amount=principal,
                transaction_date=date.today(),
                counterparty=loan.lender_name,
                reference_code=loan.loan_account_no,
                notes=f"e-NWR pledge loan disbursement against {enwr.enwr_number}",
            )
        )
        db.session.flush()
        AuditService.log("fintech.enwr_pledge_disbursed", "pledge_loan_drawdown", loan.id, actor=user, details={"ltv_pct": ltv})
        db.session.commit()
        return loan.to_dict()

    @staticmethod
    def mark_to_market(user: User, loan_id: int, new_price_inr_qtl: float) -> dict:
        loan = db.session.get(PledgeLoanDrawdown, loan_id)
        if not loan:
            raise ApiError("Pledge loan not found.", status_code=404, code="LOAN_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, loan.enwr.farm)
        if new_price_inr_qtl <= 0:
            raise ApiError("Market price must be positive.", status_code=400, code="INVALID_PRICE")

        enwr = loan.enwr
        enwr.benchmark_price_inr_qtl = new_price_inr_qtl
        enwr.market_valuation_inr = round(float(enwr.quantity_quintals) * float(new_price_inr_qtl), 2)
        new_ltv = round((float(loan.outstanding_inr) / max(1.0, float(enwr.market_valuation_inr))) * 100.0, 2)
        loan.current_ltv_pct = new_ltv
        loan.margin_call_triggered = new_ltv >= MARGIN_CALL_LTV_PCT
        db.session.commit()
        return loan.to_dict()

    @staticmethod
    def repay_and_release(user: User, loan_id: int, amount_inr: float) -> dict:
        loan = db.session.get(PledgeLoanDrawdown, loan_id)
        if not loan:
            raise ApiError("Pledge loan not found.", status_code=404, code="LOAN_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, loan.enwr.farm)

        amt = float(amount_inr)
        if amt <= 0:
            raise ApiError("Repayment amount must be positive.", status_code=400, code="INVALID_AMOUNT")
        loan.outstanding_inr = max(0.0, round(float(loan.outstanding_inr) - amt, 2))
        loan.current_ltv_pct = round((float(loan.outstanding_inr) / max(1.0, float(loan.enwr.market_valuation_inr))) * 100.0, 2)
        loan.margin_call_triggered = loan.current_ltv_pct >= MARGIN_CALL_LTV_PCT
        if loan.outstanding_inr == 0.0:
            loan.status = "settled"
            loan.enwr.pledge_status = "released"
        db.session.commit()
        return loan.to_dict()

    @staticmethod
    def list_pledge_loans(user: User) -> list[dict]:
        query = PledgeLoanDrawdown.query.order_by(PledgeLoanDrawdown.id.desc())
        farm_ids = IotService._accessible_farm_ids(user)
        if farm_ids is not None:
            if not farm_ids:
                return []
            query = query.filter(PledgeLoanDrawdown.farm_id.in_(farm_ids))
        return [l.to_dict() for l in query.all()]

    @staticmethod
    def create_credit_line(user: User, payload: dict) -> dict:
        farm = FarmRepository.get_by_id(payload["farm_id"])
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)
        line = CropInputCreditLine(
            farm_id=farm.id,
            borrower_id=user.id,
            credit_code=f"CRD-{uuid.uuid4().hex[:6].upper()}",
            sanctioned_limit_inr=float(payload["sanctioned_limit_inr"]),
            season_label=payload.get("season_label", "Rabi 2026-27"),
        )
        db.session.add(line)
        db.session.commit()
        return line.to_dict()

    @staticmethod
    def list_credit_lines(user: User) -> list[dict]:
        query = CropInputCreditLine.query.order_by(CropInputCreditLine.id.desc())
        farm_ids = IotService._accessible_farm_ids(user)
        if farm_ids is not None:
            if not farm_ids:
                return []
            query = query.filter(CropInputCreditLine.farm_id.in_(farm_ids))
        return [c.to_dict() for c in query.all()]
