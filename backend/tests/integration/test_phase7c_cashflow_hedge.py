"""Integration tests for Phase 7C PR #81: Cashflow VaR-95% Spot vs Forward Hedging Simulator."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_cashflow_var95_hedge_simulation_and_rbac(client, make_user, auth_headers):
    make_user("hedge.owner@farm.test", role_name="farmer")
    make_user("hedge.intruder@farm.test", role_name="farmer")
    hdr = auth_headers("hedge.owner@farm.test")["headers"]
    other_hdr = auth_headers("hedge.intruder@farm.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "Hedging Soy Valley", "district": "Ujjain", "state": "Madhya Pradesh", "total_area_acres": 10.0},
    ).get_json()["data"]["id"]

    fc_res = client.post(
        "/api/v1/finance/forecasts/generate",
        headers=hdr,
        json={
            "farm_id": farm_id,
            "forecast_name": "Kharif Soybean Liquidity Plan",
            "start_month": "2026-12",
            "horizon_months": 6,
            "opening_cash_balance": 20000.0,
            "expected_harvest_revenue": 250000.0,
        },
    )
    assert fc_res.status_code == 201
    forecast_id = fc_res.get_json()["data"]["id"]

    # Intruder RBAC enforcement
    assert (
        client.post(
            f"/api/v1/finance/forecasts/{forecast_id}/hedge-plans",
            headers=other_hdr,
            json={
                "crop_name": "Soybean",
                "hedge_ratio_pct": 60,
                "forward_lock_price_per_kg": 52.0,
                "expected_spot_price_per_kg": 54.0,
                "spot_volatility_pct": 18.0,
            },
        ).status_code
        == 403
    )
    assert client.get(f"/api/v1/finance/forecasts/{forecast_id}/hedge-plans", headers=other_hdr).status_code == 403

    sim = client.post(
        f"/api/v1/finance/forecasts/{forecast_id}/hedge-plans",
        headers=hdr,
        json={
            "crop_name": "Soybean",
            "hedge_ratio_pct": 70.0,
            "forward_lock_price_per_kg": 52.0,
            "expected_spot_price_per_kg": 54.0,
            "spot_volatility_pct": 20.0,
        },
    )
    assert sim.status_code == 201
    d = sim.get_json()["data"]
    assert d["hedged_var95_floor"] > d["unhedged_var95_floor"]
    assert d["downside_protection_gain"] > 0

    listed = client.get(f"/api/v1/finance/forecasts/{forecast_id}/hedge-plans", headers=hdr)
    assert listed.status_code == 200
    assert len(listed.get_json()["data"]["items"]) == 1


def test_migration_0064_upgrade_downgrade(tmp_path, monkeypatch):
    from agrimind import create_app

    db_file = tmp_path / "mig_0064.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    with isolated_app.app_context():
        command.upgrade(cfg, "20261208_0064")
        assert "cashflow_hedge_plans" in set(inspect(create_engine(db_url)).get_table_names())

        command.downgrade(cfg, "20261208_0063")
        assert "cashflow_hedge_plans" not in set(inspect(create_engine(db_url)).get_table_names())

        command.upgrade(cfg, "20261208_0064")
        assert "cashflow_hedge_plans" in set(inspect(create_engine(db_url)).get_table_names())
