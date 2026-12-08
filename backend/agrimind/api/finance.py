"""Farm Finance & Profitability API Blueprint."""

from datetime import date

from flask import Blueprint, Response, jsonify, request

from agrimind.common.decorators import get_current_user, permissions_required
from agrimind.common.errors import ApiError
from agrimind.common.pagination import get_pagination_params
from agrimind.schemas.finance_schemas import (
    BreakEvenAnalysisSchema,
    FarmExpenseBudgetCreateSchema,
    FarmLoanCreateSchema,
    FarmLoanRepaymentSchema,
    FinanceTransactionCreateSchema,
    FinanceTransactionUpdateSchema,
)
from agrimind.schemas.finance_forecast_schemas import ForecastGenerateSchema, ForecastScenarioCreateSchema
from agrimind.schemas.crop_insurance_schemas import (
    InsuranceClaimCreateSchema,
    InsuranceClaimTransitionSchema,
    InsurancePolicyCreateSchema,
)
from agrimind.services.cashflow_forecast_service import CashflowForecastService
from agrimind.services.crop_insurance_service import CropInsuranceService
from agrimind.services.finance_credit_service import FinanceCreditService
from agrimind.services.finance_service import FinanceService

finance_bp = Blueprint("finance", __name__)
tx_create_schema = FinanceTransactionCreateSchema()
tx_update_schema = FinanceTransactionUpdateSchema()
budget_create_schema = FarmExpenseBudgetCreateSchema()
loan_create_schema = FarmLoanCreateSchema()
repayment_schema = FarmLoanRepaymentSchema()
breakeven_schema = BreakEvenAnalysisSchema()
forecast_gen_schema = ForecastGenerateSchema()
scenario_create_schema = ForecastScenarioCreateSchema()
policy_create_schema = InsurancePolicyCreateSchema()
claim_create_schema = InsuranceClaimCreateSchema()
claim_transition_schema = InsuranceClaimTransitionSchema()


def _parse_int_arg(name: str) -> int | None:
    raw = request.args.get(name)
    if raw is None or raw == "":
        return None
    if not raw.isdigit():
        raise ApiError(f"Invalid integer value for '{name}'.", status_code=400, code="INVALID_PARAMETER")
    return int(raw)


def _parse_date_arg(name: str) -> date | None:
    raw = request.args.get(name)
    if not raw:
        return None
    try:
        return date.fromisoformat(raw)
    except ValueError as exc:
        raise ApiError(f"Invalid ISO date for '{name}'.", status_code=400, code="INVALID_PARAMETER") from exc


@finance_bp.get("/transactions")
@permissions_required("finance:read")
def list_finance_transactions():
    user = get_current_user()
    page, per_page = get_pagination_params()
    data = FinanceService.list_transactions(
        user=user,
        page=page,
        per_page=per_page,
        farm_id=_parse_int_arg("farm_id"),
        plot_id=_parse_int_arg("plot_id"),
        entry_type=request.args.get("entry_type"),
        category=request.args.get("category"),
        crop_name=request.args.get("crop_name"),
        season=request.args.get("season"),
        date_from=_parse_date_arg("date_from"),
        date_to=_parse_date_arg("date_to"),
        search=request.args.get("search"),
    )
    return jsonify({"status": "ok", "data": data}), 200


@finance_bp.post("/transactions")
@permissions_required("finance:manage")
def create_finance_transaction():
    user = get_current_user()
    payload = tx_create_schema.load(request.get_json(silent=True) or {})
    record = FinanceService.create_transaction(user, payload)
    return jsonify({"status": "ok", "data": record}), 201


@finance_bp.put("/transactions/<int:tx_id>")
@permissions_required("finance:manage")
def update_finance_transaction(tx_id: int):
    user = get_current_user()
    payload = tx_update_schema.load(request.get_json(silent=True) or {})
    record = FinanceService.update_transaction(user, tx_id, payload)
    return jsonify({"status": "ok", "data": record}), 200


@finance_bp.delete("/transactions/<int:tx_id>")
@permissions_required("finance:manage")
def delete_finance_transaction(tx_id: int):
    user = get_current_user()
    FinanceService.delete_transaction(user, tx_id)
    return jsonify({"status": "ok", "message": "Financial transaction deleted successfully."}), 200


@finance_bp.get("/budgets")
@permissions_required("finance:read")
def list_expense_budgets():
    user = get_current_user()
    page, per_page = get_pagination_params()
    data = FinanceService.list_budgets(
        user, page, per_page, farm_id=_parse_int_arg("farm_id"), season=request.args.get("season")
    )
    return jsonify({"status": "ok", "data": data}), 200


@finance_bp.post("/budgets")
@permissions_required("finance:manage")
def create_expense_budget():
    user = get_current_user()
    payload = budget_create_schema.load(request.get_json(silent=True) or {})
    data = FinanceService.create_budget(user, payload)
    return jsonify({"status": "ok", "data": data}), 201


@finance_bp.get("/profitability")
@permissions_required("finance:read")
def get_profitability_report():
    user = get_current_user()
    data = FinanceService.get_profitability_report(
        user, farm_id=_parse_int_arg("farm_id"), season=request.args.get("season")
    )
    return jsonify({"status": "ok", "data": data}), 200


@finance_bp.get("/export.csv")
@permissions_required("finance:read")
def export_finance_csv():
    user = get_current_user()
    csv_body = FinanceService.export_transactions_csv(
        user, farm_id=_parse_int_arg("farm_id"), season=request.args.get("season")
    )
    return Response(
        csv_body,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=agrimind_finance_ledger.csv"},
    )


@finance_bp.get("/loans")
@permissions_required("finance:read")
def list_farm_loans():
    user = get_current_user()
    page, per_page = get_pagination_params()
    data = FinanceCreditService.list_loans(user, page, per_page, farm_id=_parse_int_arg("farm_id"))
    return jsonify({"status": "ok", "data": data}), 200


@finance_bp.post("/loans")
@permissions_required("finance:manage")
def create_farm_loan():
    user = get_current_user()
    payload = loan_create_schema.load(request.get_json(silent=True) or {})
    data = FinanceCreditService.create_loan(user, payload)
    return jsonify({"status": "ok", "data": data}), 201


@finance_bp.post("/loans/<int:loan_id>/repayments")
@permissions_required("finance:manage")
def record_loan_repayment(loan_id: int):
    user = get_current_user()
    payload = repayment_schema.load(request.get_json(silent=True) or {})
    data = FinanceCreditService.record_repayment(user, loan_id, payload)
    return jsonify({"status": "ok", "data": data}), 201


@finance_bp.post("/breakeven")
@permissions_required("finance:read")
def calculate_breakeven():
    user = get_current_user()
    payload = breakeven_schema.load(request.get_json(silent=True) or {})
    data = FinanceCreditService.calculate_breakeven(user, payload)
    return jsonify({"status": "ok", "data": data}), 200


@finance_bp.get("/credit-scores")
@permissions_required("finance:read")
def list_farm_credit_scores():
    user = get_current_user()
    items = FinanceCreditService.list_credit_scores(user, farm_id=_parse_int_arg("farm_id"))
    return jsonify({"status": "ok", "data": {"items": items}}), 200


@finance_bp.post("/credit-scores")
@permissions_required("finance:manage")
def evaluate_farm_credit_score():
    from marshmallow import Schema, fields

    class CreditScoreEvalSchema(Schema):
        farm_id = fields.Int(required=True)

    user = get_current_user()
    payload = CreditScoreEvalSchema().load(request.get_json(silent=True) or {})
    record = FinanceCreditService.evaluate_credit_score(user, payload["farm_id"])
    return jsonify({"status": "ok", "data": record}), 201


@finance_bp.get("/forecasts")
@permissions_required("finance:read")
def list_cashflow_forecasts():
    user = get_current_user()
    items = CashflowForecastService.list_forecasts(user, farm_id=_parse_int_arg("farm_id"))
    return jsonify({"status": "ok", "data": {"items": items}}), 200


@finance_bp.post("/forecasts/generate")
@permissions_required("finance:manage")
def generate_cashflow_forecast():
    user = get_current_user()
    payload = forecast_gen_schema.load(request.get_json(silent=True) or {})
    record = CashflowForecastService.generate_forecast(user, payload)
    return jsonify({"status": "ok", "data": record}), 201


@finance_bp.get("/forecasts/<int:forecast_id>")
@permissions_required("finance:read")
def get_cashflow_forecast(forecast_id: int):
    user = get_current_user()
    record = CashflowForecastService.get_forecast(user, forecast_id)
    return jsonify({"status": "ok", "data": record}), 200


@finance_bp.post("/forecasts/<int:forecast_id>/scenarios")
@permissions_required("finance:manage")
def create_forecast_scenario(forecast_id: int):
    user = get_current_user()
    payload = scenario_create_schema.load(request.get_json(silent=True) or {})
    record = CashflowForecastService.run_stress_scenario(user, forecast_id, payload)
    return jsonify({"status": "ok", "data": record}), 201


@finance_bp.delete("/forecasts/<int:forecast_id>")
@permissions_required("finance:manage")
def delete_cashflow_forecast(forecast_id: int):
    user = get_current_user()
    CashflowForecastService.delete_forecast(user, forecast_id)
    return jsonify({"status": "ok", "data": {"deleted": True, "id": forecast_id}}), 200


@finance_bp.get("/forecasts/<int:forecast_id>/hedge-plans")
@permissions_required("finance:read")
def list_cashflow_hedge_plans(forecast_id: int):
    user = get_current_user()
    items = CashflowForecastService.list_hedge_plans(user, forecast_id)
    return jsonify({"status": "ok", "data": {"items": items}}), 200


@finance_bp.post("/forecasts/<int:forecast_id>/hedge-plans")
@permissions_required("finance:manage")
def create_cashflow_hedge_plan(forecast_id: int):
    from marshmallow import Schema, fields, validate

    class HedgePlanSchema(Schema):
        crop_name = fields.Str(required=True, validate=validate.Length(min=2, max=100))
        hedge_ratio_pct = fields.Float(load_default=50.0)
        forward_lock_price_per_kg = fields.Float(required=True)
        expected_spot_price_per_kg = fields.Float(required=True)
        spot_volatility_pct = fields.Float(load_default=14.0)

    user = get_current_user()
    payload = HedgePlanSchema().load(request.get_json(silent=True) or {})
    record = CashflowForecastService.create_hedge_plan(user, forecast_id, payload)
    return jsonify({"status": "ok", "data": record}), 201


@finance_bp.get("/insurance/policies")
@permissions_required("finance:read")
def list_insurance_policies():
    user = get_current_user()
    items = CropInsuranceService.list_policies(user, farm_id=_parse_int_arg("farm_id"))
    return jsonify({"status": "ok", "data": {"items": items}}), 200


@finance_bp.post("/insurance/policies")
@permissions_required("finance:manage")
def create_insurance_policy():
    user = get_current_user()
    payload = policy_create_schema.load(request.get_json(silent=True) or {})
    record = CropInsuranceService.create_policy(user, payload)
    return jsonify({"status": "ok", "data": record}), 201


@finance_bp.get("/insurance/policies/<int:policy_id>/parametric-check")
@permissions_required("finance:read")
def parametric_insurance_check(policy_id: int):
    user = get_current_user()
    data = CropInsuranceService.check_parametric_trigger(user, policy_id)
    return jsonify({"status": "ok", "data": data}), 200


@finance_bp.get("/insurance/claims")
@permissions_required("finance:read")
def list_insurance_claims():
    user = get_current_user()
    items = CropInsuranceService.list_claims(
        user, farm_id=_parse_int_arg("farm_id"), policy_id=_parse_int_arg("policy_id")
    )
    return jsonify({"status": "ok", "data": {"items": items}}), 200


@finance_bp.post("/insurance/claims")
@permissions_required("finance:manage")
def file_insurance_claim():
    user = get_current_user()
    payload = claim_create_schema.load(request.get_json(silent=True) or {})
    record = CropInsuranceService.file_claim(user, payload)
    return jsonify({"status": "ok", "data": record}), 201


@finance_bp.post("/insurance/claims/<int:claim_id>/transition")
@permissions_required("finance:manage")
def transition_insurance_claim(claim_id: int):
    user = get_current_user()
    payload = claim_transition_schema.load(request.get_json(silent=True) or {})
    record = CropInsuranceService.transition_claim(user, claim_id, payload)
    return jsonify({"status": "ok", "data": record}), 200


@finance_bp.post("/insurance/farms/<int:farm_id>/parametric-audit")
@permissions_required("finance:manage")
def run_farm_parametric_insurance_audit(farm_id: int):
    body = request.get_json(silent=True) or {}
    user = get_current_user()
    data = CropInsuranceService.run_farm_parametric_audit(
        user,
        farm_id=farm_id,
        auto_file_claims=bool(body.get("auto_file_claims", False)),
    )
    return jsonify({"status": "ok", "data": data}), 200
