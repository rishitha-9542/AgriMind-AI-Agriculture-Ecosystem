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

    @staticmethod
    def list_credit_scores(user, farm_id: int | None = None) -> list[dict]:
        from agrimind.models.finance_credit_score import FarmCreditScoreReport
        from agrimind.services.farm_service import FarmService

        perms = set(user.permissions)
        if farm_id is not None:
            farm = db.session.get(Farm, farm_id)
            if not farm:
                raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
            FarmService._ensure_farm_read_access(user, farm)

        query = apply_farm_scope(
            FarmCreditScoreReport.query.join(Farm, FarmCreditScoreReport.farm_id == Farm.id),
            FarmCreditScoreReport,
            user.id,
            perms,
        )
        if farm_id is not None:
            query = query.filter(FarmCreditScoreReport.farm_id == farm_id)
        return [r.to_dict() for r in query.order_by(FarmCreditScoreReport.scored_at.desc()).all()]

    @staticmethod
    def evaluate_credit_score(user, farm_id: int) -> dict:
        import secrets
        from agrimind.models.base import utcnow
        from agrimind.models.crop_insurance import CropInsurancePolicy
        from agrimind.models.finance_credit_score import FarmCreditScoreReport
        from agrimind.models.supply_contracts import ForwardContract
        from agrimind.services.audit_service import AuditService

        farm = db.session.get(Farm, farm_id)
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        _ensure_finance_write_access(user, farm)

        txs = FinanceTransaction.query.filter_by(farm_id=farm.id).all()
        income = sum(float(t.amount) for t in txs if t.entry_type == "income")
        expense = sum(float(t.amount) for t in txs if t.entry_type == "expense")
        income_tx_count = sum(1 for t in txs if t.entry_type == "income")
        surplus = income - expense

        margin_ratio = (surplus / income) if income > 0 else 0.0
        income_stability = round(
            max(40.0, min(250.0, 90.0 + max(-30.0, margin_ratio * 110.0) + min(50.0, income_tx_count * 15.0))),
            2,
        )

        loans = FarmLoan.query.filter_by(farm_id=farm.id).all()
        repayment_count = sum(len(ln.repayments or []) for ln in loans)
        closed_loans = sum(1 for ln in loans if ln.status == "closed")
        annual_emi = sum(float(ln.monthly_emi) * 12.0 for ln in loans if ln.status == "active")
        outstanding = sum(float(ln.outstanding_principal) for ln in loans if ln.status == "active")

        dscr = round((max(0.0, surplus) / annual_emi) if annual_emi > 0 else (2.5 if surplus >= 0 else 1.0), 2)
        if not loans:
            repayment_score = 190.0
        else:
            debt_penalty = min(90.0, (outstanding / max(10000.0, income + 50000.0)) * 60.0)
            repayment_score = round(
                max(50.0, min(250.0, 140.0 + min(65.0, repayment_count * 18.0) + closed_loans * 25.0 - debt_penalty)),
                2,
            )

        contracts = ForwardContract.query.filter(
            ForwardContract.farm_id == farm.id,
            ForwardContract.status.in_(["accepted", "partially_fulfilled", "fulfilled"]),
        ).all()
        contracted_value = round(
            sum(float(c.contracted_quantity_kg) * float(c.guaranteed_price_per_kg) for c in contracts),
            2,
        )
        contract_score = round(
            min(250.0, 50.0 + (contracted_value / 1000.0) * 1.2) if contracts else 40.0,
            2,
        )

        policies = CropInsurancePolicy.query.filter_by(farm_id=farm.id, status="active").all()
        sum_insured = round(sum(float(p.sum_insured) for p in policies), 2)
        insurance_score = round(
            min(250.0, 120.0 + (sum_insured / 5000.0) * 1.3) if policies else 50.0,
            2,
        )

        total_score = int(round(min(1000.0, max(0.0, income_stability + repayment_score + contract_score + insurance_score))))
        if total_score >= 850:
            risk_grade = "AAA"
        elif total_score >= 760:
            risk_grade = "AA"
        elif total_score >= 680:
            risk_grade = "A"
        elif total_score >= 580:
            risk_grade = "BBB"
        elif total_score >= 480:
            risk_grade = "BB"
        elif total_score >= 380:
            risk_grade = "B"
        else:
            risk_grade = "C"

        acres = float(farm.total_area_acres or 2.0)
        base_limit = (acres * 35000.0) + max(0.0, income * 0.45) + (contracted_value * 0.25)
        recommended_limit = round(base_limit * (total_score / 750.0), 2)

        report = FarmCreditScoreReport(
            farm_id=farm.id,
            computed_by_id=user.id,
            report_code=f"CRSCORE-{secrets.token_hex(4).upper()}",
            credit_score=total_score,
            risk_grade=risk_grade,
            recommended_credit_limit=recommended_limit,
            debt_service_coverage_ratio=dscr,
            income_stability_score=income_stability,
            repayment_history_score=repayment_score,
            contract_coverage_score=contract_score,
            insurance_protection_score=insurance_score,
            factor_breakdown_json={
                "total_income": round(income, 2),
                "total_expense": round(expense, 2),
                "outstanding_debt": round(outstanding, 2),
                "contracted_value": contracted_value,
                "active_sum_insured": sum_insured,
                "active_policies_count": len(policies),
                "forward_contracts_count": len(contracts),
            },
            scored_at=utcnow(),
        )
        db.session.add(report)
        db.session.flush()
        AuditService.log(
            action="finance.credit_score_evaluated",
            entity_type="farm_credit_score_report",
            entity_id=report.id,
            actor=user,
            details={"farm_id": farm.id, "credit_score": total_score, "risk_grade": risk_grade},
        )
        db.session.commit()
        return report.to_dict()
