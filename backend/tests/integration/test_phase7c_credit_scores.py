"""Integration tests for Phase 7C PR #79: Farm Creditworthiness Scoring Engine (0-1000)."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_credit_score_evaluation_cross_module_and_rbac(client, make_user, auth_headers):
    make_user("credit.farmer@farm.test", role_name="farmer")
    make_user("credit.intruder@farm.test", role_name="farmer")
    hdr = auth_headers("credit.farmer@farm.test")["headers"]
    other_hdr = auth_headers("credit.intruder@farm.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "Bankable Green Acres", "district": "Karnal", "state": "Haryana", "total_area_acres": 15.0},
    ).get_json()["data"]["id"]

    # Positive cashflow, insured crop policy, and loan account boost score factors
    assert (
        client.post(
            "/api/v1/finance/transactions",
            headers=hdr,
            json={
                "farm_id": farm_id,
                "entry_type": "income",
                "category": "harvest_sale",
                "crop_name": "Wheat",
                "season": "Rabi-2026",
                "transaction_date": "2026-12-01",
                "amount": 180000.0,
            },
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/v1/finance/transactions",
            headers=hdr,
            json={
                "farm_id": farm_id,
                "entry_type": "income",
                "category": "subsidy",
                "crop_name": "Wheat",
                "season": "Rabi-2026",
                "transaction_date": "2026-12-02",
                "amount": 45000.0,
            },
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/v1/finance/insurance/policies",
            headers=hdr,
            json={
                "farm_id": farm_id,
                "insurer_name": "AIC India",
                "scheme_name": "PMFBY",
                "crop_name": "Wheat",
                "sum_insured": 250000.0,
                "premium_amount": 12500.0,
                "farmer_premium_share": 3750.0,
                "start_date": "2026-11-01",
                "end_date": "2027-04-30",
            },
        ).status_code
        == 201
    )

    # RBAC check: intruder cannot score another user's farm or read its scores
    assert client.post("/api/v1/finance/credit-scores", headers=other_hdr, json={"farm_id": farm_id}).status_code == 403
    assert client.get(f"/api/v1/finance/credit-scores?farm_id={farm_id}", headers=other_hdr).status_code == 403

    scored = client.post("/api/v1/finance/credit-scores", headers=hdr, json={"farm_id": farm_id})
    assert scored.status_code == 201
    data = scored.get_json()["data"]
    assert 300 <= data["credit_score"] <= 1000
    assert data["risk_grade"] in {"AAA", "AA", "A", "BBB", "BB", "B", "C"}
    assert data["recommended_credit_limit"] > 0
    assert data["insurance_protection_score"] >= 120.0

    listed = client.get(f"/api/v1/finance/credit-scores?farm_id={farm_id}", headers=hdr)
    assert listed.status_code == 200
    assert len(listed.get_json()["data"]["items"]) == 1


def test_migration_0063_upgrade_downgrade(tmp_path, monkeypatch):
    from agrimind import create_app

    db_file = tmp_path / "mig_0063.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    with isolated_app.app_context():
        command.upgrade(cfg, "20261208_0063")
        assert "farm_credit_score_reports" in set(inspect(create_engine(db_url)).get_table_names())

        command.downgrade(cfg, "20261208_0062")
        assert "farm_credit_score_reports" not in set(inspect(create_engine(db_url)).get_table_names())

        command.upgrade(cfg, "20261208_0063")
        assert "farm_credit_score_reports" in set(inspect(create_engine(db_url)).get_table_names())
