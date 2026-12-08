"""Business logic service for Farm Finance Ledger and Expense Budgets."""

import csv
import io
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

    @classmethod
    def get_profitability_report(cls, user: User, farm_id: int | None = None, season: str | None = None) -> dict:
        perms = set(user.permissions)
        txs = FinanceRepository.list_accessible_query(
            user_id=user.id, permissions=perms, farm_id=farm_id, season=season
        ).all()

        farms_query = FarmRepository.list_accessible_query(user_id=user.id, permissions=perms)
        if farm_id is not None:
            farms_query = farms_query.filter_by(id=farm_id)
        total_acres = round(sum(float(f.total_area_acres) for f in farms_query.all()), 2)

        total_income = round(sum(float(t.amount) for t in txs if t.entry_type == "income"), 2)
        total_expense = round(sum(float(t.amount) for t in txs if t.entry_type == "expense"), 2)
        net_profit = round(total_income - total_expense, 2)
        roi_pct = round((net_profit / total_expense) * 100.0, 2) if total_expense > 0 else 0.0
        margin_pct = round((net_profit / total_income) * 100.0, 2) if total_income > 0 else 0.0

        crop_map: dict[str, dict] = {}
        cat_map: dict[str, float] = {}
        month_map: dict[str, dict] = {}

        for t in txs:
            amt = float(t.amount)
            crop_key = (t.crop_name or "General Farm").strip()
            c_entry = crop_map.setdefault(
                crop_key, {"crop_name": crop_key, "income": 0.0, "expense": 0.0, "transaction_count": 0}
            )
            c_entry["transaction_count"] += 1
            if t.entry_type == "income":
                c_entry["income"] = round(c_entry["income"] + amt, 2)
            else:
                c_entry["expense"] = round(c_entry["expense"] + amt, 2)
                cat_map[t.category] = round(cat_map.get(t.category, 0.0) + amt, 2)

            m_key = t.transaction_date.strftime("%Y-%m")
            m_entry = month_map.setdefault(m_key, {"month": m_key, "income": 0.0, "expense": 0.0})
            m_entry[t.entry_type] = round(m_entry[t.entry_type] + amt, 2)

        by_crop = []
        for entry in crop_map.values():
            np = round(entry["income"] - entry["expense"], 2)
            roi = round((np / entry["expense"]) * 100.0, 2) if entry["expense"] > 0 else 0.0
            by_crop.append({**entry, "net_profit": np, "roi_pct": roi})
        by_crop.sort(key=lambda r: r["net_profit"], reverse=True)

        by_expense_category = [
            {
                "category": cat,
                "total_amount": val,
                "share_pct": round((val / total_expense) * 100.0, 2) if total_expense > 0 else 0.0,
            }
            for cat, val in sorted(cat_map.items(), key=lambda kv: kv[1], reverse=True)
        ]

        monthly_cashflow = [
            {**entry, "net_cashflow": round(entry["income"] - entry["expense"], 2)}
            for entry in sorted(month_map.values(), key=lambda r: r["month"])
        ]

        return {
            "summary": {
                "total_income": total_income,
                "total_expense": total_expense,
                "net_profit": net_profit,
                "roi_pct": roi_pct,
                "profit_margin_pct": margin_pct,
                "total_acres": total_acres,
                "revenue_per_acre": round(total_income / total_acres, 2) if total_acres > 0 else 0.0,
                "cost_per_acre": round(total_expense / total_acres, 2) if total_acres > 0 else 0.0,
                "profit_per_acre": round(net_profit / total_acres, 2) if total_acres > 0 else 0.0,
            },
            "by_crop": by_crop,
            "by_expense_category": by_expense_category,
            "monthly_cashflow": monthly_cashflow,
        }

    @classmethod
    def export_transactions_csv(cls, user: User, farm_id: int | None = None, season: str | None = None) -> str:
        txs = FinanceRepository.list_accessible_query(
            user_id=user.id, permissions=set(user.permissions), farm_id=farm_id, season=season
        ).all()
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(
            [
                "ledger_code",
                "transaction_date",
                "entry_type",
                "category",
                "crop_name",
                "season",
                "amount",
                "payment_method",
                "counterparty",
                "description",
            ]
        )
        from agrimind.common.security import sanitize_csv_cell

        for t in txs:
            writer.writerow(
                [
                    sanitize_csv_cell(t.ledger_code),
                    sanitize_csv_cell(t.transaction_date.isoformat()),
                    sanitize_csv_cell(t.entry_type),
                    sanitize_csv_cell(t.category),
                    sanitize_csv_cell(t.crop_name or ""),
                    sanitize_csv_cell(t.season or ""),
                    f"{float(t.amount):.2f}",
                    sanitize_csv_cell(t.payment_method),
                    sanitize_csv_cell(t.counterparty or ""),
                    sanitize_csv_cell(t.description or ""),
                ]
            )
        return buf.getvalue()
