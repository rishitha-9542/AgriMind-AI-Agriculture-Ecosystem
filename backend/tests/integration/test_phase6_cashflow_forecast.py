"""Integration tests for Phase 6 Cashflow Forecasting & Liquidity Stress Scenarios."""

from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_cashflow_forecast_integrates_loans_and_stress_scenarios(client, make_user, auth_headers):
    make_user("cash.farmer@agrimind.test", role_name="farmer")
    hdr = auth_headers("cash.farmer@agrimind.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "Solapur Credit Farm", "district": "Solapur", "state": "Maharashtra", "total_area_acres": 8.0},
    ).get_json()["data"]["id"]

    # Create active farm loan so forecast picks up real monthly EMI outflow
    loan_resp = client.post(
        "/api/v1/finance/loans",
        headers=hdr,
        json={
            "farm_id": farm_id,
            "lender_name": "Bank of India KCC",
            "loan_type": "crop_kcc",
            "principal_amount": 120000.0,
            "interest_rate_pct": 7.0,
            "tenure_months": 12,
            "disbursement_date": "2026-11-01",
        },
    )
    assert loan_resp.status_code == 201
    expected_emi = loan_resp.get_json()["data"]["monthly_emi"]

    fc_resp = client.post(
        "/api/v1/finance/forecasts/generate",
        headers=hdr,
        json={
            "farm_id": farm_id,
            "forecast_name": "6-Month Rabi Cashflow",
            "start_month": "2026-12",
            "horizon_months": 6,
            "opening_cash_balance": 45000.0,
            "include_active_loans": True,
            "expected_harvest_revenue": 220000.0,
            "monthly_operating_expense": 12000.0,
        },
    )
    assert fc_resp.status_code == 201
    fc = fc_resp.get_json()["data"]
    assert len(fc["monthly_projections"]) == 6
    assert abs(fc["monthly_projections"][0]["loan_emi_outflow"] - expected_emi) < 0.05

    scen = client.post(
        f"/api/v1/finance/forecasts/{fc['id']}/scenarios",
        headers=hdr,
        json={
            "scenario_name": "Severe Drought & Cost Spike",
            "yield_shock_pct": -30.0,
            "price_shock_pct": -10.0,
            "input_cost_shock_pct": 20.0,
        },
    )
    assert scen.status_code == 201
    sdata = scen.get_json()["data"]
    assert sdata["projected_ending_balance"] < fc["monthly_projections"][-1]["closing_balance"]
    assert sdata["debt_service_coverage_ratio"] < 9.99


def test_cashflow_forecast_migration_0037_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0037.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        eng = create_engine(db_url)
        command.upgrade(cfg, "20261208_0037")
        assert {"financial_forecasts", "forecast_scenarios"}.issubset(set(inspect(eng).get_table_names()))

        command.downgrade(cfg, "20261208_0036")
        down_tables = set(inspect(eng).get_table_names())
        assert "forecast_scenarios" not in down_tables
        assert "scouting_missions" in down_tables

        command.upgrade(cfg, "head")
        eng.dispose()
        db.session.remove()
