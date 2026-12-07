"""Phase 4 PR 17 integration tests: Farm finance ledger CRUD, budgets, RBAC isolation, and migration 0016."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_finance_ledger_budgets_and_isolation(client, make_user, auth_headers):
    make_user("fin.farmer@example.com", role_name="farmer", full_name="Finance Farmer")
    make_user("fin.other@example.com", role_name="farmer", full_name="Other Farmer")

    farmer_hdr = auth_headers("fin.farmer@example.com")["headers"]
    other_hdr = auth_headers("fin.other@example.com")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=farmer_hdr,
        json={"name": "Prosperity Acres", "total_area_acres": 15.0, "district": "Karnal", "state": "Haryana"},
    ).get_json()["data"]["id"]

    # Create seasonal fertilizer budget of 15,000 for Rabi-2026
    bgt_res = client.post(
        "/api/v1/finance/budgets",
        headers=farmer_hdr,
        json={"farm_id": farm_id, "season": "Rabi-2026", "category": "fertilizer", "allocated_amount": 15000.0},
    )
    assert bgt_res.status_code == 201

    # Log 18,000 fertilizer expense -> exceeds budget!
    exp_res = client.post(
        "/api/v1/finance/transactions",
        headers=farmer_hdr,
        json={
            "farm_id": farm_id,
            "entry_type": "expense",
            "category": "fertilizer",
            "crop_name": "Wheat",
            "season": "Rabi-2026",
            "transaction_date": "2026-12-02",
            "amount": 18000.0,
            "counterparty": "IFFCO Kendra",
        },
    )
    assert exp_res.status_code == 201

    budgets = client.get(f"/api/v1/finance/budgets?farm_id={farm_id}", headers=farmer_hdr).get_json()["data"]["items"]
    assert budgets[0]["spent_amount"] == 18000.0
    assert budgets[0]["is_over_budget"] is True
    assert budgets[0]["utilization_pct"] == 120.0

    # Other farmer sees 0 transactions & cannot write to farm_id
    assert client.get("/api/v1/finance/transactions", headers=other_hdr).get_json()["data"]["pagination"]["total"] == 0
    assert (
        client.post(
            "/api/v1/finance/transactions",
            headers=other_hdr,
            json={
                "farm_id": farm_id,
                "entry_type": "income",
                "category": "harvest_sale",
                "transaction_date": "2026-12-03",
                "amount": 5000.0,
            },
        ).status_code
        == 403
    )


def test_finance_migration_0016_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0016.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        engine = create_engine(db_url)
        command.upgrade(cfg, "20261207_0016")
        tables_up = set(inspect(engine).get_table_names())
        assert {"finance_transactions", "farm_expense_budgets"}.issubset(tables_up)

        command.downgrade(cfg, "20261207_0015")
        tables_down = set(inspect(engine).get_table_names())
        assert "farm_expense_budgets" not in tables_down
        assert "finance_transactions" not in tables_down
        assert "marketplace_payments" in tables_down

        command.upgrade(cfg, "head")
        engine.dispose()
        db.session.remove()
