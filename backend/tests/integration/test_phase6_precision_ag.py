"""Integration tests for Phase 6 Precision Agriculture GeoZones & Variable-Rate Prescriptions."""

from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_precision_geo_zones_vra_generation_and_geojson_export(client, make_user, auth_headers):
    make_user("precision.farmer@agrimind.test", role_name="farmer")
    hdr = auth_headers("precision.farmer@agrimind.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "Spatial Farm", "district": "Belgaum", "state": "Karnataka", "total_area_acres": 12.0},
    ).get_json()["data"]["id"]

    plot_id = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=hdr,
        json={"name": "East Block", "area_acres": 6.0, "soil_type": "Black Cotton", "irrigation_type": "Drip"},
    ).get_json()["data"]["id"]

    # Map high-vigor and waterlogged GeoJSON polygons
    z1 = client.post(
        "/api/v1/precision/zones",
        headers=hdr,
        json={
            "plot_id": plot_id,
            "zone_code": "Z1-HIGH",
            "zone_name": "Elevated Ridge Zone",
            "ndvi_score": 0.76,
            "ndwi_score": 0.18,
            "moisture_index": 52.0,
            "geojson_polygon": {
                "type": "Polygon",
                "coordinates": [[[74.49, 15.84], [74.492, 15.84], [74.492, 15.842], [74.49, 15.842], [74.49, 15.84]]],
            },
        },
    )
    z2 = client.post(
        "/api/v1/precision/zones",
        headers=hdr,
        json={
            "plot_id": plot_id,
            "zone_code": "Z2-LOW",
            "zone_name": "Low Basin Drainage Zone",
            "ndvi_score": 0.44,
            "ndwi_score": 0.52,
            "moisture_index": 84.0,
            "geojson_polygon": {
                "type": "Polygon",
                "coordinates": [[[74.493, 15.84], [74.495, 15.84], [74.495, 15.842], [74.493, 15.842], [74.493, 15.84]]],
            },
        },
    )
    assert z1.status_code == 201
    assert z2.status_code == 201
    assert z1.get_json()["data"]["zone_class"] == "high_vigor"
    assert z2.get_json()["data"]["zone_class"] == "waterlogged"

    # Generate Variable-Rate Prescription Map across both zones
    vra = client.post(f"/api/v1/precision/plots/{plot_id}/vra/generate", headers=hdr)
    assert vra.status_code == 201
    vdata = vra.get_json()["data"]
    assert vdata["zones_evaluated"] == 2
    assert vdata["prescriptions_created"] >= 2

    # Transition first prescription -> approved -> applied
    rx_id = vdata["items"][0]["id"]
    assert (
        client.post(f"/api/v1/precision/prescriptions/{rx_id}/transition", headers=hdr, json={"status": "approved"}).status_code
        == 200
    )
    applied = client.post(
        f"/api/v1/precision/prescriptions/{rx_id}/transition", headers=hdr, json={"status": "applied"}
    )
    assert applied.status_code == 200
    assert applied.get_json()["data"]["applied_at"] is not None

    # GeoJSON FeatureCollection export
    geojson = client.get(f"/api/v1/precision/plots/{plot_id}/geojson", headers=hdr)
    assert geojson.status_code == 200
    fc = geojson.get_json()["data"]
    assert fc["type"] == "FeatureCollection"
    assert len(fc["features"]) == 2


def test_precision_migration_0035_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0035.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        eng = create_engine(db_url)
        command.upgrade(cfg, "20261208_0035")
        assert {"plot_geo_zones", "variable_rate_prescriptions"}.issubset(
            set(inspect(eng).get_table_names())
        )

        command.downgrade(cfg, "20261208_0034")
        down_tables = set(inspect(eng).get_table_names())
        assert "variable_rate_prescriptions" not in down_tables
        assert "preventive_spray_protocols" in down_tables

        command.upgrade(cfg, "head")
        eng.dispose()
        db.session.remove()
