"""Marshmallow validation schemas for Farm Finance Ledger and Expense Budgets."""

from marshmallow import Schema, fields, validate

from agrimind.common.constants import FINANCE_CATEGORIES, FINANCE_ENTRY_TYPES, PAYMENT_METHODS


class FinanceTransactionCreateSchema(Schema):
    farm_id = fields.Int(required=True)
    plot_id = fields.Int(load_default=None, allow_none=True)
    entry_type = fields.Str(required=True, validate=validate.OneOf(FINANCE_ENTRY_TYPES))
    category = fields.Str(required=True, validate=validate.OneOf(FINANCE_CATEGORIES))
    crop_name = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=80))
    season = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=40))
    transaction_date = fields.Date(required=True)
    amount = fields.Float(required=True, validate=validate.Range(min=0.01, max=100000000.0))
    payment_method = fields.Str(load_default="upi", validate=validate.OneOf(PAYMENT_METHODS))
    counterparty = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=150))
    reference_no = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=100))
    description = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=2000))


class FinanceTransactionUpdateSchema(Schema):
    entry_type = fields.Str(validate=validate.OneOf(FINANCE_ENTRY_TYPES))
    category = fields.Str(validate=validate.OneOf(FINANCE_CATEGORIES))
    crop_name = fields.Str(allow_none=True, validate=validate.Length(max=80))
    season = fields.Str(allow_none=True, validate=validate.Length(max=40))
    transaction_date = fields.Date()
    amount = fields.Float(validate=validate.Range(min=0.01, max=100000000.0))
    payment_method = fields.Str(validate=validate.OneOf(PAYMENT_METHODS))
    counterparty = fields.Str(allow_none=True, validate=validate.Length(max=150))
    reference_no = fields.Str(allow_none=True, validate=validate.Length(max=100))
    description = fields.Str(allow_none=True, validate=validate.Length(max=2000))


class FarmExpenseBudgetCreateSchema(Schema):
    farm_id = fields.Int(required=True)
    season = fields.Str(required=True, validate=validate.Length(min=2, max=40))
    category = fields.Str(required=True, validate=validate.OneOf(FINANCE_CATEGORIES))
    allocated_amount = fields.Float(required=True, validate=validate.Range(min=1.0, max=100000000.0))
    notes = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=1000))


class FarmLoanCreateSchema(Schema):
    farm_id = fields.Int(required=True)
    lender_name = fields.Str(required=True, validate=validate.Length(min=2, max=140))
    loan_type = fields.Str(
        load_default="crop_kcc",
        validate=validate.OneOf(("crop_kcc", "term_loan", "equipment_loan", "micro_irrigation", "other")),
    )
    principal_amount = fields.Float(required=True, validate=validate.Range(min=100.0, max=100000000.0))
    interest_rate_pct = fields.Float(load_default=7.0, validate=validate.Range(min=0.0, max=48.0))
    tenure_months = fields.Int(load_default=12, validate=validate.Range(min=1, max=360))
    disbursement_date = fields.Date(required=True)
    maturity_date = fields.Date(load_default=None, allow_none=True)
    purpose = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=200))


class FarmLoanRepaymentSchema(Schema):
    payment_date = fields.Date(required=True)
    amount_paid = fields.Float(required=True, validate=validate.Range(min=1.0, max=100000000.0))
    payment_method = fields.Str(load_default="bank_transfer", validate=validate.OneOf(PAYMENT_METHODS))
    reference_no = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=100))


class BreakEvenAnalysisSchema(Schema):
    farm_id = fields.Int(load_default=None, allow_none=True)
    crop_name = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=80))
    season = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=40))
    expected_yield_units = fields.Float(required=True, validate=validate.Range(min=1.0, max=10000000.0))
    expected_price_per_unit = fields.Float(required=True, validate=validate.Range(min=0.1, max=1000000.0))
    additional_projected_cost = fields.Float(load_default=0.0, validate=validate.Range(min=0.0, max=100000000.0))
