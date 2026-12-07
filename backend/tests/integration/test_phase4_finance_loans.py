"""Phase 4 PR 31 integration tests: Farm credit loans, EMI repayments, break-even calculator, and migration 0025."""

from datetime import date
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_farm_loans_repayments_and_breakeven_analysis(client, make_user, auth_headers):
    make_user("fin31.farmer@example.com", role_name="farmer", full_name="Loan Farmer")
    hdr = auth_headers("fin31.farmer@example.com")["headers"]

    farm = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "KCC Credit Farm", "district": "Satara", "state": "Maharashtra", "total_area_acres": 8.0, "ownership_type": "owned"},
    )
    assert farm.status_code == 201
    fid = farm.get_json()["data"]["id"]

    # Record a seasonal expense of 20,000
    assert (
        client.post(
            "/api/v1/finance/transactions",
            headers=hdr,
            json={
                "farm_id": fid,
                "entry_type": "expense",
                "category": "fertilizer",
                "crop_name": "Sugarcane",
                "season": "Kharif-2026",
                "transaction_date": date.today().isoformat(),
                "amount": 20000,
            },
        ).status_code
        == 201
    )

    # Create KCC Loan of 100,000 @ 0% or 7% interest
    loan = client.post(
        "/api/v1/finance/loans",
        headers=hdr,
        json={
            "farm_id": fid,
            "lender_name": "District Co-op Bank",
            "loan_type": "crop_kcc",
            "principal_amount": 100000,
            "interest_rate_pct": 0.0,
            "tenure_months": 10,
            "disbursement_date": date.today().isoformat(),
        },
    )
    assert loan.status_code == 201
    lid = loan.get_json()["data"]["id"]
    assert loan.get_json()["data"]["monthly_emi"] == 10000.0

    # Record full repayment -> status closes automatically
    rep = client.post(
        f"/api/v1/finance/loans/{lid}/repayments",
        headers=hdr,
        json={"payment_date": date.today().isoformat(), "amount_paid": 100000, "reference_no": "UTR9988"},
    )
    assert rep.status_code == 201
    assert rep.get_json()["data"]["loan"]["status"] == "closed"
    assert rep.get_json()["data"]["loan"]["outstanding_principal"] == 0.0

    # Break-even analysis: cost = 20k + 10k extra = 30k; expected 1000 kg @ 50 -> 50k revenue, breakeven 30/kg & 600kg
    be = client.post(
        "/api/v1/finance/breakeven",
        headers=hdr,
        json={
            "farm_id": fid,
            "crop_name": "Sugarcane",
            "expected_yield_units": 1000,
            "expected_price_per_unit": 50,
            "additional_projected_cost": 10000,
        },
    )
    assert be.status_code == 200
    data = be.get_json()["data"]
    assert data["total_cost"] == 30000.0
    assert data["breakeven_price_per_unit"] == 30.0
    assert data["breakeven_yield_units"] == 600.0
    assert data["projected_net_profit"] == 20000.0
    assert len(data["scenarios"]) == 3


def test_farm_loans_migration_0025_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0025.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        engine = create_engine(db_url)
        command.upgrade(cfg, "20261207_0025")
        assert {"farm_loans", "farm_loan_repayments"}.issubset(set(inspect(engine).get_table_names()))

        command.downgrade(cfg, "20261207_0024")
        tables_down = set(inspect(engine).get_table_names())
        assert "farm_loan_repayments" not in tables_down
        assert "farm_loans" not in tables_down
        assert "marketplace_reviews" in tables_down

        command.upgrade(cfg, "head")
        engine.dispose()
        db.session.remove()
