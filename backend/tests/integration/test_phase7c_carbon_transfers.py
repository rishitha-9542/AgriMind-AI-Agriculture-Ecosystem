"""Integration tests for Phase 7C PR #84: Carbon Credit Tranche Allocations & Buyer Registry Transfers."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_carbon_credit_tranche_allocations_and_rbac(client, make_user, auth_headers):
    make_user("carb7c.owner@farm.test", role_name="farmer")
    make_user("carb7c.intruder@farm.test", role_name="farmer")
    hdr = auth_headers("carb7c.owner@farm.test")["headers"]
    other_hdr = auth_headers("carb7c.intruder@farm.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "Satara Carbon Plot", "district": "Satara", "state": "Maharashtra", "total_area_acres": 20.0},
    ).get_json()["data"]["id"]

    prac = client.post(
        "/api/v1/sustainability/carbon/practices",
        headers=hdr,
        json={
            "farm_id": farm_id,
            "practice_type": "agroforestry",
            "area_acres": 15.0,
            "duration_months": 24,
            "start_date": "2026-12-01",
            "soil_type": "Black Cotton",
        },
    )
    assert prac.status_code == 201
    log_id = prac.get_json()["data"]["id"]

    assert (
        client.patch(
            f"/api/v1/sustainability/carbon/practices/{log_id}/verify",
            headers=hdr,
            json={"notes": "Satellite NDVI confirmed"},
        ).status_code
        == 200
    )

    batch_res = client.post(
        "/api/v1/sustainability/carbon/batches/mint",
        headers=hdr,
        json={"farm_id": farm_id, "registry_standard": "Verra-VM0042"},
    )
    assert batch_res.status_code == 201
    batch = batch_res.get_json()["data"]
    batch_id = batch["id"]
    total_tco2e = float(batch["net_credits_tco2e"])
    half_tranche = round(total_tco2e / 2.0, 2)

    # RBAC enforcement
    assert (
        client.post(
            f"/api/v1/sustainability/carbon/batches/{batch_id}/allocate",
            headers=other_hdr,
            json={"buyer_entity": "Unauthorized Corp", "tonnes_transferred": half_tranche},
        ).status_code
        == 403
    )

    # Over-allocation rejected
    assert (
        client.post(
            f"/api/v1/sustainability/carbon/batches/{batch_id}/allocate",
            headers=hdr,
            json={"buyer_entity": "Green Foods", "tonnes_transferred": total_tco2e + 5.0},
        ).status_code
        == 400
    )

    # Allocate first tranche
    tr1 = client.post(
        f"/api/v1/sustainability/carbon/batches/{batch_id}/allocate",
        headers=hdr,
        json={"buyer_entity": "Deccan Green Foods", "tonnes_transferred": half_tranche},
    )
    assert tr1.status_code == 201
    d1 = tr1.get_json()["data"]
    assert d1["batch_status"] == "partially_allocated"
    assert d1["transfer_code"].startswith("CRBX-")
    assert len(d1["registry_certificate_hash"]) == 64

    # Allocate remaining tranche -> fully retired
    rem = round(total_tco2e - half_tranche, 4)
    tr2 = client.post(
        f"/api/v1/sustainability/carbon/batches/{batch_id}/allocate",
        headers=hdr,
        json={"buyer_entity": "Global Offset Trust", "tonnes_transferred": rem},
    )
    assert tr2.status_code == 201
    assert tr2.get_json()["data"]["batch_status"] == "retired"

    # Tenant isolation on transfers list
    assert len(client.get(f"/api/v1/sustainability/carbon/transfers?farm_id={farm_id}", headers=hdr).get_json()["data"]["items"]) == 2
    assert client.get(f"/api/v1/sustainability/carbon/transfers?farm_id={farm_id}", headers=other_hdr).status_code == 403


def test_migration_0066_upgrade_downgrade(tmp_path, monkeypatch):
    from agrimind import create_app

    db_file = tmp_path / "mig_0066.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    with isolated_app.app_context():
        command.upgrade(cfg, "20261208_0066")
        assert "carbon_credit_transfers" in set(inspect(create_engine(db_url)).get_table_names())

        command.downgrade(cfg, "20261208_0065")
        assert "carbon_credit_transfers" not in set(inspect(create_engine(db_url)).get_table_names())

        command.upgrade(cfg, "20261208_0066")
        assert "carbon_credit_transfers" in set(inspect(create_engine(db_url)).get_table_names())
