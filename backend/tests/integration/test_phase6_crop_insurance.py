"""Integration tests for Phase 6 Crop Insurance Policies, Parametric Checks & Payout Settlement."""

from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_insurance_policy_parametric_check_claim_and_ledger_settlement(client, make_user, auth_headers):
    make_user("ins.farmer@agrimind.test", role_name="farmer")
    hdr = auth_headers("ins.farmer@agrimind.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "Marathwada Farm", "district": "Latur", "state": "Maharashtra", "total_area_acres": 6.0},
    ).get_json()["data"]["id"]

    # Log dry weather inside policy period so parametric rainfall deficit check triggers
    client.post(
        "/api/v1/weather/observations",
        headers=hdr,
        json={
            "farm_id": farm_id,
            "observed_date": "2026-12-01",
            "temp_min_c": 20.0,
            "temp_max_c": 36.0,
            "humidity_pct": 35.0,
            "rainfall_mm": 0.0,
            "wind_speed_kmh": 10.0,
        },
    )

    pol_resp = client.post(
        "/api/v1/finance/insurance/policies",
        headers=hdr,
        json={
            "farm_id": farm_id,
            "insurer_name": "AIC India",
            "scheme_name": "PMFBY Kharif",
            "crop_name": "Soybean",
            "coverage_type": "weather_parametric",
            "sum_insured": 150000.0,
            "premium_amount": 7500.0,
            "farmer_premium_share": 3000.0,
            "threshold_rainfall_deficit_pct": 30.0,
            "start_date": "2026-11-01",
            "end_date": "2027-03-31",
        },
    )
    assert pol_resp.status_code == 201
    pol = pol_resp.get_json()["data"]
    assert pol["subsidy_amount"] == 4500.0

    # Parametric check evaluates dry deficit
    pcheck = client.get(f"/api/v1/finance/insurance/policies/{pol['id']}/parametric-check", headers=hdr)
    assert pcheck.status_code == 200
    pdata = pcheck.get_json()["data"]
    assert pdata["parametric_trigger_met"] is True
    assert pdata["computed_rainfall_deficit_pct"] == 100.0

    # File claim (40% loss = 60,000) and settle directly to FinanceTransaction ledger
    claim_resp = client.post(
        "/api/v1/finance/insurance/claims",
        headers=hdr,
        json={
            "policy_id": pol["id"],
            "loss_cause": "drought",
            "incident_date": "2026-12-05",
            "estimated_yield_loss_pct": 40.0,
        },
    )
    assert claim_resp.status_code == 201
    claim_id = claim_resp.get_json()["data"]["id"]
    assert claim_resp.get_json()["data"]["claim_amount"] == 60000.0

    paid = client.post(
        f"/api/v1/finance/insurance/claims/{claim_id}/transition",
        headers=hdr,
        json={"status": "paid", "approved_payout": 55000.0},
    )
    assert paid.status_code == 200
    settled = paid.get_json()["data"]
    assert settled["status"] == "paid"
    assert settled["finance_tx_id"] is not None

    # Verify auto-created income entry in Finance Ledger!
    txs = client.get(f"/api/v1/finance/transactions?farm_id={farm_id}", headers=hdr).get_json()["data"]["items"]
    assert any(t["id"] == settled["finance_tx_id"] and t["amount"] == 55000.0 for t in txs)


def test_crop_insurance_migration_0038_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0038.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        eng = create_engine(db_url)
        command.upgrade(cfg, "20261208_0038")
        assert {"crop_insurance_policies", "insurance_claims"}.issubset(set(inspect(eng).get_table_names()))

        command.downgrade(cfg, "20261208_0037")
        down_tables = set(inspect(eng).get_table_names())
        assert "insurance_claims" not in down_tables
        assert "financial_forecasts" in down_tables

        command.upgrade(cfg, "head")
        eng.dispose()
        db.session.remove()
