"""Business logic service for Farm Finance Ledger and Expense Budgets."""

import uuid
from datetime import date

from agrimind.common.errors import ApiError
from agrimind.common.pagination import paginate_query
from agrimind.extensions import db
from agrimind.models.finance import FarmExpenseBudget, FinanceTransaction
from agrimind.models.user import User
from agrimind.repositories.farm_repository import FarmRepository, PlotRepository
from agrimind.repositories.finance_repository import FinanceRepository
from agrimind.services.audit_service import AuditService
from agrimind.services.farm_service import FarmService


def _ensure_finance_write_access(user: User, farm) -> None:
    perms = set(user.permissions)
    if "farms:manage_all" in perms:
        return
    if "farms:manage_own" in perms and farm.owner_id == user.id:
        return
    if "farms:manage_assigned" in perms and farm.assigned_officer_id == user.id:
        return
    raise ApiError("You do not have permission to manage financial records for this farm.", status_code=403, code="FORBIDDEN_FINANCE_ACCESS")


class FinanceService:
    """Manages farm income/expense transactions and seasonal cost budgets."""

    @classmethod
    def list_transactions(
        cls,
        user: User,
        page: int,
        per_page: int,
        farm_id: int | None = None,
        plot_id: int | None = None,
        entry_type: str | None = None,
        category: str | None = None,
        crop_name: str | None = None,
        season: str | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        search: str | None = None,
    ) -> dict:
        query = FinanceRepository.list_accessible_query(
            user_id=user.id,
            permissions=set(user.permissions),
            farm_id=farm_id,
            plot_id=plot_id,
            entry_type=entry_type,
            category=category,
            crop_name=crop_name,
            season=season,
            date_from=date_from,
            date_to=date_to,
            search=search,
        )
        return paginate_query(query, lambda tx: tx.to_dict(), page, per_page)

    @classmethod
    def create_transaction(cls, user: User, data: dict) -> dict:
        farm = FarmRepository.get_by_id(data["farm_id"])
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        _ensure_finance_write_access(user, farm)

        plot_id = data.get("plot_id")
        plot = None
        if plot_id is not None:
            plot = PlotRepository.get_by_id(plot_id)
            if not plot:
                raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
            if plot.farm_id != farm.id:
                raise ApiError("Plot belongs to a different farm.", status_code=400, code="PLOT_FARM_MISMATCH")

        tx = FinanceTransaction(
            farm_id=farm.id,
            plot_id=plot_id,
            recorded_by_id=user.id,
            ledger_code=f"FIN-{uuid.uuid4().hex[:6].upper()}",
            entry_type=data["entry_type"],
            category=data["category"],
            crop_name=data.get("crop_name") or (plot.current_crop if plot else None),
            season=data.get("season"),
            transaction_date=data["transaction_date"],
            amount=data["amount"],
            payment_method=data.get("payment_method", "upi"),
            counterparty=data.get("counterparty"),
            reference_no=data.get("reference_no"),
            description=data.get("description"),
        )
        db.session.add(tx)
        db.session.flush()
        AuditService.log(
            action=f"finance.{tx.entry_type}",
            entity_type="finance_transaction",
            entity_id=tx.id,
            actor=user,
            details={"ledger_code": tx.ledger_code, "category": tx.category, "amount": float(tx.amount)},
        )
        db.session.commit()
        return tx.to_dict()

    @classmethod
    def update_transaction(cls, user: User, tx_id: int, data: dict) -> dict:
        tx = FinanceRepository.get_by_id(tx_id)
        if not tx:
            raise ApiError("Finance transaction not found.", status_code=404, code="FINANCE_TX_NOT_FOUND")
        _ensure_finance_write_access(user, tx.farm)

        for field in (
            "entry_type",
            "category",
            "crop_name",
            "season",
            "transaction_date",
            "amount",
            "payment_method",
            "counterparty",
            "reference_no",
            "description",
        ):
            if field in data:
                setattr(tx, field, data[field])

        AuditService.log(
            action="finance.update",
            entity_type="finance_transaction",
            entity_id=tx.id,
            actor=user,
            details={"updated_fields": sorted(data.keys())},
        )
        db.session.commit()
        return tx.to_dict()

    @classmethod
    def delete_transaction(cls, user: User, tx_id: int) -> None:
        tx = FinanceRepository.get_by_id(tx_id)
        if not tx:
            raise ApiError("Finance transaction not found.", status_code=404, code="FINANCE_TX_NOT_FOUND")
        perms = set(user.permissions)
        if "farms:manage_all" not in perms and not ("farms:manage_own" in perms and tx.farm.owner_id == user.id):
            raise ApiError("Only farm owner or admin can delete financial entries.", status_code=403, code="FORBIDDEN_FINANCE_DELETE")
        code = tx.ledger_code
        db.session.delete(tx)
        AuditService.log(
            action="finance.delete",
            entity_type="finance_transaction",
            entity_id=tx_id,
            actor=user,
            details={"ledger_code": code},
        )
        db.session.commit()

    @staticmethod
    def _serialize_budget(budget: FarmExpenseBudget) -> dict:
        d = budget.to_dict()
        spent = FinanceRepository.sum_expenses_for_budget(budget.farm_id, budget.season, budget.category)
        alloc = float(budget.allocated_amount)
        util = round((spent / alloc) * 100.0, 2) if alloc > 0 else 0.0
        d["spent_amount"] = round(spent, 2)
        d["remaining_amount"] = round(alloc - spent, 2)
        d["utilization_pct"] = util
        d["is_over_budget"] = spent > alloc
        return d

    @classmethod
    def list_budgets(cls, user: User, page: int, per_page: int, farm_id: int | None = None, season: str | None = None) -> dict:
        query = FinanceRepository.list_budgets_query(user.id, set(user.permissions), farm_id=farm_id, season=season)
        return paginate_query(query, cls._serialize_budget, page, per_page)

    @classmethod
    def create_budget(cls, user: User, data: dict) -> dict:
        farm = FarmRepository.get_by_id(data["farm_id"])
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        _ensure_finance_write_access(user, farm)
        FarmService._ensure_farm_read_access(user, farm)

        b = FarmExpenseBudget(
            farm_id=farm.id,
            created_by_id=user.id,
            season=data["season"].strip(),
            category=data["category"],
            allocated_amount=data["allocated_amount"],
            notes=data.get("notes"),
        )
        db.session.add(b)
        db.session.flush()
        AuditService.log(
            action="finance_budget.create",
            entity_type="farm_expense_budget",
            entity_id=b.id,
            actor=user,
            details={"season": b.season, "category": b.category, "allocated_amount": float(b.allocated_amount)},
        )
        db.session.commit()
        return cls._serialize_budget(b)
