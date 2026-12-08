"""Integration tests for Phase 7B PR #74: Edge LoRaWAN/MQTT Gateway Store-and-Forward Sync."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_edge_gateway_sync_idempotent_batch_and_rbac(client, make_user, auth_headers):
    make_user("gw7b.farmer@farm.test", role_name="farmer")
    make_user("gw7b.other@farm.test", role_name="farmer")
    hdr = auth_headers("gw7b.farmer@farm.test")["headers"]
    other_hdr = auth_headers("gw7b.other@farm.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "LoRaWAN Valley", "district": "Nashik", "state": "Maharashtra", "total_area_acres": 18.0},
    ).get_json()["data"]["id"]

    assert (
        client.post(
            "/api/v1/iot/devices",
            headers=hdr,
            json={"farm_id": farm_id, "device_uid": "EDGE-NODE-01", "name": "Edge Node 1", "device_type": "soil_moisture"},
        ).status_code
        == 201
    )

    payload = {
        "farm_id": farm_id,
        "gateway_uid": "LORA-GW-01",
        "sync_batch_uid": "BATCH-20261208-001",
        "latency_ms": 210,
        "packets": [
            {"device_uid": "EDGE-NODE-01", "soil_moisture_pct": 42.0, "rssi_dbm": -78},
            {"device_uid": "EDGE-NODE-01", "soil_moisture_pct": 43.0, "rssi_dbm": -80},
            {"device_uid": "UNKNOWN-NODE", "soil_moisture_pct": 50.0},
        ],
    }

    assert client.post("/api/v1/iot/gateways/sync", headers=other_hdr, json=payload).status_code == 403

    first = client.post("/api/v1/iot/gateways/sync", headers=hdr, json=payload)
    assert first.status_code == 201
    d1 = first.get_json()["data"]
    assert d1["packets_received"] == 3
    assert d1["packets_ingested"] == 2
    assert d1["avg_rssi_dbm"] == -79
    assert d1["duplicate_replayed"] is False

    # Replay same batch UID idempotently returns existing record without double-ingesting
    replay = client.post("/api/v1/iot/gateways/sync", headers=hdr, json=payload)
    assert replay.status_code == 201
    assert replay.get_json()["data"]["duplicate_replayed"] is True

    listed = client.get(f"/api/v1/iot/gateways/sync?farm_id={farm_id}", headers=hdr)
    assert listed.status_code == 200
    assert len(listed.get_json()["data"]["items"]) == 1


def test_migration_0060_upgrade_downgrade(tmp_path, monkeypatch):
    from agrimind import create_app

    db_file = tmp_path / "mig_0060.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    with isolated_app.app_context():
        command.upgrade(cfg, "20261208_0060")
        assert "iot_edge_gateway_syncs" in set(inspect(create_engine(db_url)).get_table_names())

        command.downgrade(cfg, "20261208_0059")
        assert "iot_edge_gateway_syncs" not in set(inspect(create_engine(db_url)).get_table_names())

        command.upgrade(cfg, "20261208_0060")
        assert "iot_edge_gateway_syncs" in set(inspect(create_engine(db_url)).get_table_names())
