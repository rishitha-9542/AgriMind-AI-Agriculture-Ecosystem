"""Phase 7C End-to-End Finance, Marketplace & Enterprise Integration Suite (PRs #76-#84)."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

from scripts.verify_mysql_schema import EXPECTED_CORE_TABLES


def test_phase7c_expected_core_tables_parity_and_full_head_upgrade(tmp_path, monkeypatch):
    batch_c_tables = (
        "cooperative_pool_settlements",
        "marketplace_tax_invoices",
        "farm_credit_score_reports",
        "cashflow_hedge_plans",
        "tenant_usage_snapshots",
        "carbon_credit_transfers",
    )
    assert len(EXPECTED_CORE_TABLES) >= 115
    for tbl in batch_c_tables:
        assert tbl in EXPECTED_CORE_TABLES

    from agrimind import create_app

    db_file = tmp_path / "full_0066.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    with isolated_app.app_context():
        command.upgrade(cfg, "20261208_0066")
        tables = set(inspect(create_engine(db_url)).get_table_names())
        missing = sorted(set(batch_c_tables) - tables)
        assert missing == []


def test_phase7c_closed_loop_commerce_finance_and_enterprise_workflow(client, make_user, auth_headers):
    make_user("suite7c.farmer@farm.test", role_name="farmer")
    make_user("suite7c.buyer@farm.test", role_name="farmer")
    make_user("suite7c.admin@agrimind.test", role_name="admin")
    f_hdr = auth_headers("suite7c.farmer@farm.test")["headers"]
    b_hdr = auth_headers("suite7c.buyer@farm.test")["headers"]
    a_hdr = auth_headers("suite7c.admin@agrimind.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=f_hdr,
        json={"name": "Sangli Agribusiness Estate", "district": "Sangli", "state": "Maharashtra", "total_area_acres": 18.0},
    ).get_json()["data"]["id"]

    # 1. Mandi Volatility Signal + FPO Pool Pledge & Pro-Rata Settlement -> Finance Income Ledger
    assert (
        client.post(
            "/api/v1/marketplace/mandi-benchmarks",
            headers=f_hdr,
            json={
                "market_name": "Sangli APMC",
                "district": "Sangli",
                "state": "Maharashtra",
                "crop_name": "Turmeric",
                "price_date": "2026-12-08",
                "min_price_quintal": 7200,
                "modal_price_quintal": 7600,
                "max_price_quintal": 8000,
            },
        ).status_code
        == 201
    )
    assert client.get("/api/v1/marketplace/mandi/volatility?crop_name=Turmeric", headers=f_hdr).status_code == 200

    pool_id = client.post(
        "/api/v1/marketplace/pools",
        headers=f_hdr,
        json={
            "title": "Sangli Haldi Bulk Pool",
            "crop_name": "Turmeric",
            "district": "Sangli",
            "target_quantity_kg": 500,
            "floor_price_per_kg": 70.0,
            "closing_date": "2026-12-30",
        },
    ).get_json()["data"]["id"]
    assert client.post(f"/api/v1/marketplace/pools/{pool_id}/pledge", headers=f_hdr, json={"farm_id": farm_id, "quantity_kg": 500}).status_code == 200
    settle = client.post(
        f"/api/v1/marketplace/pools/{pool_id}/settle",
        headers=f_hdr,
        json={"buyer_name": "Deccan Spice Exports", "final_price_per_kg": 78.0, "commission_pct": 2.0},
    )
    assert settle.status_code == 201

    # 2. Marketplace Produce Order + GST/HSN Invoice
    listing_id = client.post(
        "/api/v1/marketplace/listings",
        headers=f_hdr,
        json={"title": "Cured Turmeric Fingers", "crop_name": "Turmeric", "category": "spices", "available_quantity": 300, "min_order_quantity": 10, "unit": "kg", "price_per_unit": 85.0},
    ).get_json()["data"]["id"]
    ord_id = client.post(
        "/api/v1/marketplace/orders",
        headers=b_hdr,
        json={"items": [{"listing_id": listing_id, "quantity": 50}]},
    ).get_json()["data"]["id"]
    inv = client.post(f"/api/v1/marketplace/orders/{ord_id}/invoice", headers=f_hdr, json={"supply_type": "intra_state"})
    assert inv.status_code == 201
    assert inv.get_json()["data"]["hsn_code"] == "0910"

    # 3. Insurance Policy + Parametric Weather Audit + Credit Score + Cashflow VaR-95% Hedge
    assert (
        client.post(
            "/api/v1/finance/insurance/policies",
            headers=f_hdr,
            json={"farm_id": farm_id, "insurer_name": "AIC India", "scheme_name": "PMFBY", "crop_name": "Turmeric", "sum_insured": 200000, "premium_amount": 10000, "farmer_premium_share": 3000, "start_date": "2026-11-01", "end_date": "2027-04-30"},
        ).status_code
        == 201
    )
    assert client.post("/api/v1/finance/insurance/farms/{}/parametric-audit".format(farm_id), headers=f_hdr, json={"auto_file_claims": False}).status_code == 200

    score = client.post("/api/v1/finance/credit-scores", headers=f_hdr, json={"farm_id": farm_id})
    assert score.status_code == 201
    assert score.get_json()["data"]["credit_score"] >= 300

    fc_id = client.post(
        "/api/v1/finance/forecasts/generate",
        headers=f_hdr,
        json={"farm_id": farm_id, "forecast_name": "Haldi Cashflow", "start_month": "2026-12", "horizon_months": 6, "opening_cash_balance": 25000, "expected_harvest_revenue": 180000},
    ).get_json()["data"]["id"]
    assert (
        client.post(
            f"/api/v1/finance/forecasts/{fc_id}/hedge-plans",
            headers=f_hdr,
            json={"crop_name": "Turmeric", "hedge_ratio_pct": 65, "forward_lock_price_per_kg": 78, "expected_spot_price_per_kg": 80, "spot_volatility_pct": 18},
        ).status_code
        == 201
    )

    # 4. Admin Tenant Usage Metering + Unified ESG/Governance CSV Export
    assert client.post("/api/v1/reports/quotas/meter", headers=a_hdr, json={}).status_code == 201
    bundle_csv = client.get("/api/v1/reports/governance/unified-bundle.csv", headers=a_hdr)
    assert bundle_csv.status_code == 200
    assert "gst_invoices_issued" in bundle_csv.get_data(as_text=True)
