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
