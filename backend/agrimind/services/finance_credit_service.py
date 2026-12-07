"""Service layer for Agricultural Credit Loans, EMI tracking, and Seasonal Break-Even Calculator."""

from decimal import Decimal
import uuid

from agrimind.common.errors import ApiError
from agrimind.common.pagination import paginate_query
from agrimind.extensions import db
from agrimind.models.farm import Farm
from agrimind.models.finance import FinanceTransaction
from agrimind.models.finance_credit import FarmLoan, FarmLoanRepayment
from agrimind.repositories.scope import apply_farm_scope
from agrimind.services.finance_service import _ensure_finance_write_access


def _compute_emi(principal: float, annual_rate_pct: float, months: int) -> float:
    if months <= 0:
        return round(principal, 2)
    monthly_rate = (annual_rate_pct / 100.0) / 12.0
    if monthly_rate == 0:
        return round(principal / months, 2)
    factor = (1.0 + monthly_rate) ** months
    return round(principal * monthly_rate * factor / (factor - 1.0), 2)


class FinanceCreditService:
    """Manages farm credit loans, EMI principal/interest splits, and crop break-even models."""

    @staticmethod
    def list_loans(user, page: int, per_page: int, farm_id: int | None = None) -> dict:
        perms = set(user.permissions)
        query = apply_farm_scope(
            FarmLoan.query.join(Farm, FarmLoan.farm_id == Farm.id),
            FarmLoan,
            user.id,
            perms,
        )
        if farm_id:
            query = query.filter(FarmLoan.farm_id == farm_id)
        query = query.order_by(FarmLoan.disbursement_date.desc(), FarmLoan.id.desc())
        return paginate_query(query, lambda item: item.to_dict(), page, per_page)

    @staticmethod
    def create_loan(user, payload: dict) -> dict:
        farm = db.session.get(Farm, payload["farm_id"])
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        _ensure_finance_write_access(user, farm)

        principal = float(payload["principal_amount"])
        rate = float(payload.get("interest_rate_pct", 7.0))
        tenure = int(payload.get("tenure_months", 12))
        emi = _compute_emi(principal, rate, tenure)

        loan = FarmLoan(
            farm_id=farm.id,
            created_by_id=user.id,
            loan_code=f"LON-{uuid.uuid4().hex[:8].upper()}",
            lender_name=payload["lender_name"].strip(),
            loan_type=payload.get("loan_type", "crop_kcc"),
            principal_amount=Decimal(str(principal)),
            interest_rate_pct=Decimal(str(rate)),
            tenure_months=tenure,
            monthly_emi=Decimal(str(emi)),
            outstanding_principal=Decimal(str(principal)),
            disbursement_date=payload["disbursement_date"],
            maturity_date=payload.get("maturity_date"),
            status="active",
            purpose=payload.get("purpose"),
        )
        db.session.add(loan)
        db.session.commit()
        return loan.to_dict()

    @staticmethod
    def record_repayment(user, loan_id: int, payload: dict) -> dict:
        loan = db.session.get(FarmLoan, loan_id)
        if not loan:
            raise ApiError("Farm loan not found.", status_code=404, code="LOAN_NOT_FOUND")
        _ensure_finance_write_access(user, loan.farm)
        if loan.status == "closed":
            raise ApiError("Loan is already fully repaid and closed.", status_code=409, code="LOAN_CLOSED")

        paid = Decimal(str(payload["amount_paid"]))
        monthly_rate = Decimal(str(loan.interest_rate_pct)) / Decimal("1200")
        interest_due = (loan.outstanding_principal * monthly_rate).quantize(Decimal("0.01"))
        interest_comp = min(paid, interest_due)
        principal_comp = (paid - interest_comp).quantize(Decimal("0.01"))
        principal_applied = min(loan.outstanding_principal, principal_comp)
        loan.outstanding_principal = max(Decimal("0.00"), (loan.outstanding_principal - principal_applied).quantize(Decimal("0.01")))
        if loan.outstanding_principal <= Decimal("0.00"):
            loan.status = "closed"

        repayment = FarmLoanRepayment(
            loan_id=loan.id,
            recorded_by_id=user.id,
            payment_date=payload["payment_date"],
            amount_paid=paid,
            principal_component=principal_applied,
            interest_component=interest_comp,
            payment_method=payload.get("payment_method", "bank_transfer"),
            reference_no=payload.get("reference_no"),
        )
        db.session.add(repayment)
        db.session.commit()
        return {"loan": loan.to_dict(), "repayment": repayment.to_dict()}

    @staticmethod
    def calculate_breakeven(user, payload: dict) -> dict:
        perms = set(user.permissions)
        query = apply_farm_scope(
            FinanceTransaction.query.join(Farm, FinanceTransaction.farm_id == Farm.id),
            FinanceTransaction,
            user.id,
            perms,
        ).filter(FinanceTransaction.entry_type == "expense")

        if payload.get("farm_id"):
            query = query.filter(FinanceTransaction.farm_id == payload["farm_id"])
        if payload.get("crop_name"):
            query = query.filter(FinanceTransaction.crop_name == payload["crop_name"])
        if payload.get("season"):
            query = query.filter(FinanceTransaction.season == payload["season"])

        recorded_expense = round(sum(float(t.amount) for t in query.all()), 2)
        projected_extra = round(float(payload.get("additional_projected_cost", 0.0)), 2)
        total_cost = round(recorded_expense + projected_extra, 2)

        exp_yield = float(payload["expected_yield_units"])
        exp_price = float(payload["expected_price_per_unit"])
        projected_revenue = round(exp_yield * exp_price, 2)
        projected_profit = round(projected_revenue - total_cost, 2)

        breakeven_price = round(total_cost / exp_yield, 2)
        breakeven_yield = round(total_cost / exp_price, 2)

        scenarios = []
        for label, mult in (("pessimistic_minus_10pct", 0.9), ("baseline", 1.0), ("optimistic_plus_10pct", 1.1)):
            rev = round(projected_revenue * mult, 2)
            scenarios.append(
                {
                    "scenario": label,
                    "projected_revenue": rev,
                    "net_profit": round(rev - total_cost, 2),
                }
            )

        return {
            "recorded_expense": recorded_expense,
            "additional_projected_cost": projected_extra,
            "total_cost": total_cost,
            "expected_yield_units": exp_yield,
            "expected_price_per_unit": exp_price,
            "breakeven_price_per_unit": breakeven_price,
            "breakeven_yield_units": breakeven_yield,
            "projected_revenue": projected_revenue,
            "projected_net_profit": projected_profit,
            "scenarios": scenarios,
        }
