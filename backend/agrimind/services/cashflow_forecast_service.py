"""Phase 6 Multi-Horizon Working Capital Cashflow & Stress Testing Service."""

from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.crop_rotation import CropRotationPlan
from agrimind.models.finance import FinanceTransaction
from agrimind.models.finance_credit import FarmLoan
from agrimind.models.finance_forecast import FinancialForecast, ForecastScenario
from agrimind.models.user import User
from agrimind.repositories.farm_repository import FarmRepository
from agrimind.services.audit_service import AuditService
from agrimind.services.farm_service import FarmService
from agrimind.services.iot_service import IotService


def _add_months(ym: str, offset: int) -> str:
    year, month = map(int, ym.split("-"))
    total = year * 12 + (month - 1) + offset
    return f"{total // 12:04d}-{(total % 12) + 1:02d}"


class CashflowForecastService:
    @staticmethod
    def list_forecasts(user: User, farm_id: int | None = None) -> list[dict]:
        query = FinancialForecast.query.order_by(FinancialForecast.created_at.desc())
        if farm_id is not None:
            farm = FarmRepository.get_by_id(farm_id)
            if not farm:
                raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
            FarmService._ensure_farm_read_access(user, farm)
            query = query.filter(FinancialForecast.farm_id == farm_id)
        else:
            farm_ids = IotService._accessible_farm_ids(user)
            if farm_ids is not None:
                if not farm_ids:
                    return []
                query = query.filter(FinancialForecast.farm_id.in_(farm_ids))
        return [item.to_dict() for item in query.all()]

    @staticmethod
    def get_forecast(user: User, forecast_id: int) -> dict:
        forecast = db.session.get(FinancialForecast, forecast_id)
        if not forecast:
            raise ApiError("Financial forecast not found.", status_code=404, code="FORECAST_NOT_FOUND")
        FarmService._ensure_farm_read_access(user, forecast.farm)
        return forecast.to_dict()

    @staticmethod
    def generate_forecast(user: User, payload: dict) -> dict:
        farm = FarmRepository.get_by_id(payload["farm_id"])
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)

        horizon = payload.get("horizon_months", 6)
        start_month = payload.get("start_month", "2026-12")
        opening = float(payload.get("opening_cash_balance", 50000.0))

        # Determine baseline monthly expense burn from historical transactions or area default
        txs = FinanceTransaction.query.filter_by(farm_id=farm.id).all()
        hist_expenses = [float(t.amount) for t in txs if t.entry_type == "expense"]
        inferred_burn = round(sum(hist_expenses) / max(1, len(set(t.transaction_date.strftime("%Y-%m") for t in txs if t.entry_type == "expense"))), 2) if hist_expenses else round(float(farm.total_area_acres) * 2800.0, 2)
        base_opex = payload.get("monthly_operating_expense")
        if base_opex is None:
            base_opex = max(2500.0, inferred_burn)

        # Active loan EMI obligation
        monthly_emi = 0.0
        if payload.get("include_active_loans", True):
            active_loans = FarmLoan.query.filter_by(farm_id=farm.id, status="active").all()
            monthly_emi = round(sum(float(ln.monthly_emi) for ln in active_loans), 2)

        # Seasonal revenue estimate from active CropRotationPlans or area yield proxy
        planned_rev = payload.get("expected_harvest_revenue")
        if planned_rev is None:
            rot_plans = []
            if payload.get("include_rotation_plans", True):
                rot_plans = CropRotationPlan.query.filter_by(farm_id=farm.id).all()
            if rot_plans:
                planned_rev = round(
                    sum(float(s.estimated_revenue) for p in rot_plans for s in p.seasons[:1]), 2
                )
            else:
                planned_rev = round(float(farm.total_area_acres) * 26000.0, 2)

        monthly_series = []
        balance = opening
        lowest = opening
        gap_months = 0
        net_total = 0.0

        harvest_month_idx = max(1, horizon - 2)
        mid_cycle_idx = max(1, horizon // 2 - 1) if horizon >= 6 else -1

        for idx in range(horizon):
            ym = _add_months(start_month, idx)
            inflow = 0.0
            if idx == mid_cycle_idx and horizon >= 6:
                inflow = round(planned_rev * 0.3, 2)
            elif idx == harvest_month_idx:
                inflow = round(planned_rev * (0.7 if mid_cycle_idx >= 0 else 1.0), 2)

            # Front-load sowing/input costs in early months
            opex_mult = 1.35 if idx in (0, 1) else (0.85 if idx >= horizon - 1 else 1.0)
            opex = round(base_opex * opex_mult, 2)
            net_m = round(inflow - opex - monthly_emi, 2)
            balance = round(balance + net_m, 2)
            net_total += net_m
            if balance < lowest:
                lowest = balance
            if balance < 0:
                gap_months += 1

            monthly_series.append(
                {
                    "month": ym,
                    "projected_inflow": inflow,
                    "operating_outflow": opex,
                    "loan_emi_outflow": monthly_emi,
                    "net_cashflow": net_m,
                    "closing_balance": balance,
                }
            )

        risk_grade = "deficit_alert" if gap_months > 0 else ("tight" if lowest < 15000.0 else "healthy")
        forecast = FinancialForecast(
            farm_id=farm.id,
            created_by_id=user.id,
            forecast_name=payload["forecast_name"].strip(),
            start_month=start_month,
            horizon_months=horizon,
            opening_cash_balance=opening,
            include_active_loans=payload.get("include_active_loans", True),
            include_rotation_plans=payload.get("include_rotation_plans", True),
            baseline_net_cashflow=round(net_total, 2),
            lowest_projected_balance=round(lowest, 2),
            liquidity_gap_months=gap_months,
            risk_grade=risk_grade,
            monthly_projections_json=monthly_series,
        )
        db.session.add(forecast)
        db.session.flush()
        AuditService.log(
            action="finance.cashflow_forecast_generated",
            entity_type="financial_forecast",
            entity_id=forecast.id,
            actor=user,
            details={"farm_id": farm.id, "horizon_months": horizon, "risk_grade": risk_grade},
        )
        db.session.commit()
        return forecast.to_dict()

    @staticmethod
    def run_stress_scenario(user: User, forecast_id: int, payload: dict) -> dict:
        forecast = db.session.get(FinancialForecast, forecast_id)
        if not forecast:
            raise ApiError("Financial forecast not found.", status_code=404, code="FORECAST_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, forecast.farm)

        yield_mult = 1.0 + (payload.get("yield_shock_pct", 0.0) / 100.0)
        price_mult = 1.0 + (payload.get("price_shock_pct", 0.0) / 100.0)
        cost_mult = 1.0 + (payload.get("input_cost_shock_pct", 0.0) / 100.0)

        balance = float(forecast.opening_cash_balance)
        min_bal = balance
        total_operating_ebitda = 0.0
        total_debt_service = 0.0
        series = []

        for row in forecast.monthly_projections_json or []:
            inflow = round(float(row["projected_inflow"]) * yield_mult * price_mult, 2)
            opex = round(float(row["operating_outflow"]) * cost_mult, 2)
            emi = float(row["loan_emi_outflow"])
            net_m = round(inflow - opex - emi, 2)
            balance = round(balance + net_m, 2)
            min_bal = min(min_bal, balance)
            total_operating_ebitda += inflow - opex
            total_debt_service += emi
            series.append(
                {
                    "month": row["month"],
                    "projected_inflow": inflow,
                    "operating_outflow": opex,
                    "loan_emi_outflow": emi,
                    "net_cashflow": net_m,
                    "closing_balance": balance,
                }
            )

        dscr = round(total_operating_ebitda / total_debt_service, 2) if total_debt_service > 0 else 9.99
        scenario = ForecastScenario(
            forecast_id=forecast.id,
            created_by_id=user.id,
            scenario_name=payload["scenario_name"].strip(),
            yield_shock_pct=payload.get("yield_shock_pct", 0.0),
            price_shock_pct=payload.get("price_shock_pct", 0.0),
            input_cost_shock_pct=payload.get("input_cost_shock_pct", 0.0),
            projected_ending_balance=round(balance, 2),
            min_cash_balance=round(min_bal, 2),
            debt_service_coverage_ratio=max(-10.0, min(99.0, dscr)),
            monthly_series_json=series,
        )
        db.session.add(scenario)
        db.session.flush()
        AuditService.log(
            action="finance.forecast_scenario_run",
            entity_type="forecast_scenario",
            entity_id=scenario.id,
            actor=user,
            details={"forecast_id": forecast.id, "dscr": scenario.debt_service_coverage_ratio},
        )
        db.session.commit()
        return scenario.to_dict()

    @staticmethod
    def delete_forecast(user: User, forecast_id: int) -> None:
        forecast = db.session.get(FinancialForecast, forecast_id)
        if not forecast:
            raise ApiError("Financial forecast not found.", status_code=404, code="FORECAST_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, forecast.farm)
        db.session.delete(forecast)
        db.session.commit()

    @staticmethod
    def list_hedge_plans(user: User, forecast_id: int) -> list[dict]:
        from agrimind.models.finance_hedging import CashflowHedgePlan

        forecast = db.session.get(FinancialForecast, forecast_id)
        if not forecast:
            raise ApiError("Financial forecast not found.", status_code=404, code="FORECAST_NOT_FOUND")
        FarmService._ensure_farm_read_access(user, forecast.farm)
        rows = CashflowHedgePlan.query.filter_by(forecast_id=forecast.id).order_by(CashflowHedgePlan.created_at.desc()).all()
        return [row.to_dict() for row in rows]

    @staticmethod
    def create_hedge_plan(user: User, forecast_id: int, payload: dict) -> dict:
        import secrets
        from agrimind.models.finance_hedging import CashflowHedgePlan

        forecast = db.session.get(FinancialForecast, forecast_id)
        if not forecast:
            raise ApiError("Financial forecast not found.", status_code=404, code="FORECAST_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, forecast.farm)

        hedge_ratio_pct = float(payload.get("hedge_ratio_pct", 50.0))
        fwd_price = float(payload["forward_lock_price_per_kg"])
        spot_price = float(payload["expected_spot_price_per_kg"])
        vol_pct = float(payload.get("spot_volatility_pct", 14.0))

        if hedge_ratio_pct < 0 or hedge_ratio_pct > 100:
            raise ApiError("hedge_ratio_pct must be between 0 and 100.", status_code=400, code="INVALID_HEDGE_RATIO")
        if fwd_price <= 0 or spot_price <= 0:
            raise ApiError("Forward and spot prices must be positive.", status_code=400, code="INVALID_PRICE")
        if vol_pct < 0 or vol_pct > 80:
            raise ApiError("spot_volatility_pct must be between 0 and 80.", status_code=400, code="INVALID_VOLATILITY")

        series = list(forecast.monthly_projections_json or [])
        total_inflow = sum(float(r.get("projected_inflow", 0.0)) for r in series)
        total_outflow = sum(float(r.get("operating_outflow", 0.0)) + float(r.get("loan_emi_outflow", 0.0)) for r in series)
        opening = float(forecast.opening_cash_balance)

        # 95% one-tailed Gaussian price downside shock: spot_p5 = spot * (1 - 1.645 * sigma)
        spot_p5 = spot_price * max(0.25, 1.0 - (1.645 * (vol_pct / 100.0)))
        unhedged_ratio = spot_p5 / spot_price
        h_weight = hedge_ratio_pct / 100.0
        hedged_ratio = (h_weight * (fwd_price / spot_price)) + ((1.0 - h_weight) * unhedged_ratio)

        unhedged_floor = round(opening + (total_inflow * unhedged_ratio) - total_outflow, 2)
        hedged_floor = round(opening + (total_inflow * hedged_ratio) - total_outflow, 2)
        gain = round(hedged_floor - unhedged_floor, 2)

        if gain > 0 and unhedged_floor < 15000.0:
            action = "increase_forward_hedge"
        elif gain >= 0:
            action = "maintain_balanced_hedge"
        else:
            action = "hold_spot_exposure"

        plan = CashflowHedgePlan(
            forecast_id=forecast.id,
            created_by_id=user.id,
            plan_code=f"HEDGE-{secrets.token_hex(4).upper()}",
            crop_name=str(payload["crop_name"]).strip(),
            hedge_ratio_pct=round(hedge_ratio_pct, 2),
            forward_lock_price_per_kg=round(fwd_price, 2),
            expected_spot_price_per_kg=round(spot_price, 2),
            spot_volatility_pct=round(vol_pct, 2),
            unhedged_var95_floor=unhedged_floor,
            hedged_var95_floor=hedged_floor,
            downside_protection_gain=gain,
            recommended_action=action,
        )
        db.session.add(plan)
        db.session.flush()
        AuditService.log(
            action="finance.cashflow_hedge_plan_created",
            entity_type="cashflow_hedge_plan",
            entity_id=plan.id,
            actor=user,
            details={"forecast_id": forecast.id, "plan_code": plan.plan_code, "downside_protection_gain": gain},
        )
        db.session.commit()
        return plan.to_dict()
