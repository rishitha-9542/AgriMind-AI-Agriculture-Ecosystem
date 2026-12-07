"""Repository layer for Farm Finance Transactions and Budgets."""

from datetime import date

from sqlalchemy import func, or_

from agrimind.extensions import db
from agrimind.models.farm import Farm
from agrimind.models.finance import FarmExpenseBudget, FinanceTransaction
from agrimind.repositories.scope import apply_farm_scope


class FinanceRepository:
    @staticmethod
    def get_by_id(tx_id: int) -> FinanceTransaction | None:
        return db.session.get(FinanceTransaction, tx_id)

    @staticmethod
    def list_accessible_query(
        user_id: int,
        permissions: set[str],
        farm_id: int | None = None,
        plot_id: int | None = None,
        entry_type: str | None = None,
        category: str | None = None,
        crop_name: str | None = None,
        season: str | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        search: str | None = None,
    ):
        query = apply_farm_scope(
            FinanceTransaction.query.join(Farm, FinanceTransaction.farm_id == Farm.id),
            FinanceTransaction,
            user_id,
            permissions,
        )
        if farm_id is not None:
            query = query.filter(FinanceTransaction.farm_id == farm_id)
        if plot_id is not None:
            query = query.filter(FinanceTransaction.plot_id == plot_id)
        if entry_type:
            query = query.filter(FinanceTransaction.entry_type == entry_type.strip())
        if category:
            query = query.filter(FinanceTransaction.category == category.strip())
        if crop_name:
            query = query.filter(FinanceTransaction.crop_name.ilike(f"%{crop_name.strip()}%"))
        if season:
            query = query.filter(FinanceTransaction.season.ilike(f"%{season.strip()}%"))
        if date_from is not None:
            query = query.filter(FinanceTransaction.transaction_date >= date_from)
        if date_to is not None:
            query = query.filter(FinanceTransaction.transaction_date <= date_to)
        if search:
            term = f"%{search.strip()}%"
            query = query.filter(
                or_(
                    FinanceTransaction.ledger_code.ilike(term),
                    FinanceTransaction.counterparty.ilike(term),
                    FinanceTransaction.description.ilike(term),
                )
            )
        return query.order_by(FinanceTransaction.transaction_date.desc(), FinanceTransaction.id.desc())

    @staticmethod
    def list_budgets_query(user_id: int, permissions: set[str], farm_id: int | None = None, season: str | None = None):
        query = apply_farm_scope(
            FarmExpenseBudget.query.join(Farm, FarmExpenseBudget.farm_id == Farm.id),
            FarmExpenseBudget,
            user_id,
            permissions,
        )
        if farm_id is not None:
            query = query.filter(FarmExpenseBudget.farm_id == farm_id)
        if season:
            query = query.filter(FarmExpenseBudget.season.ilike(f"%{season.strip()}%"))
        return query.order_by(FarmExpenseBudget.season.desc(), FarmExpenseBudget.id.desc())

    @staticmethod
    def sum_expenses_for_budget(farm_id: int, season: str, category: str) -> float:
        total = (
            db.session.query(func.coalesce(func.sum(FinanceTransaction.amount), 0))
            .filter(
                FinanceTransaction.farm_id == farm_id,
                FinanceTransaction.entry_type == "expense",
                FinanceTransaction.season == season,
                FinanceTransaction.category == category,
            )
            .scalar()
        )
        return float(total or 0.0)
