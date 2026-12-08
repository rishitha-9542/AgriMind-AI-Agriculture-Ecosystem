"""Integration tests for Phase 6 Soil Carbon & Regenerative Credit Ledger + Migration 0046."""

from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_carbon_practice_minting_retirement_and_scorecard(client, make_user, auth_headers):
    make_user("carbon@regen.test", role_name="farmer")
    hdr = auth_headers("carbon@regen.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "Regen Valley Farm", "district": "Nanded", "state": "Maharashtra", "total_area_acres": 10.0},
    ).get_json()["data"]["id"]

    # Log 2 regenerative practices
    p1 = client.post(
        "/api/v1/sustainability/carbon/practices",
        headers=hdr,
        json={
            "farm_id": farm_id,
            "practice_type": "no_till",
            "area_acres": 6.0,
            "duration_months": 12,
            "soil_type": "Black Cotton",
            "evidence_notes": "Zero till wheat sowing post soybean harvest",
        },
    )
    assert p1.status_code == 201
    p1_id = p1.get_json()["data"]["id"]
    assert p1.get_json()["data"]["net_verified_tonnes"] > 0

    p2 = client.post(
        "/api/v1/sustainability/carbon/practices",
        headers=hdr,
        json={
            "farm_id": farm_id,
            "practice_type": "biochar_application",
            "area_acres": 4.0,
            "duration_months": 12,
            "soil_type": "Black Cotton",
        },
    )
    assert p2.status_code == 201

    assert client.patch(f"/api/v1/sustainability/carbon/practices/{p1_id}/verify", headers=hdr, json={}).status_code == 200

    # Mint batch from eligible logs
    mint = client.post(
        "/api/v1/sustainability/carbon/batches/mint",
        headers=hdr,
        json={"farm_id": farm_id, "registry_standard": "Verra-VM0042"},
    )
    assert mint.status_code == 201
    batch = mint.get_json()["data"]
    assert len(batch["certificate_hash"]) == 64
    assert len(batch["source_log_ids"]) == 2

    # Retire batch & auto-credit farm finance
    retire = client.post(
        f"/api/v1/sustainability/carbon/batches/{batch['id']}/retire",
        headers=hdr,
        json={"buyer_entity": "GreenAgri Foods", "record_revenue": True},
    )
    assert retire.status_code == 200
    r_data = retire.get_json()["data"]
    assert r_data["status"] == "retired"
    assert r_data["finance_transaction_id"] is not None

    score = client.get(f"/api/v1/sustainability/carbon/scorecard/{farm_id}", headers=hdr)
    assert score.status_code == 200
    assert score.get_json()["data"]["practice_diversity_count"] == 2


def test_migration_0046_upgrade_downgrade(tmp_path, monkeypatch):
    from agrimind import create_app

    db_file = tmp_path / "mig_0046.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    with isolated_app.app_context():
        command.upgrade(cfg, "20261208_0046")
        tables = set(inspect(create_engine(db_url)).get_table_names())
        assert "carbon_practice_logs" in tables
        assert "carbon_credit_batches" in tables

        command.downgrade(cfg, "20261208_0045")
        tables_after = set(inspect(create_engine(db_url)).get_table_names())
        assert "carbon_credit_batches" not in tables_after

        command.upgrade(cfg, "20261208_0046")
        assert "carbon_practice_logs" in set(inspect(create_engine(db_url)).get_table_names())
