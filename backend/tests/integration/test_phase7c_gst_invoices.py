"""Integration tests for Phase 7C PR #78: Marketplace HSN/GST Tax Invoice Generator."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_gst_tax_invoice_cgst_sgst_igst_and_rbac(client, make_user, auth_headers):
    make_user("gst.seller@farm.test", role_name="farmer")
    make_user("gst.buyer@farm.test", role_name="farmer")
    make_user("gst.outsider@farm.test", role_name="farmer")
    seller_hdr = auth_headers("gst.seller@farm.test")["headers"]
    buyer_hdr = auth_headers("gst.buyer@farm.test")["headers"]
    outsider_hdr = auth_headers("gst.outsider@farm.test")["headers"]

    listing_res = client.post(
        "/api/v1/marketplace/listings",
        headers=seller_hdr,
        json={
            "title": "Sharad Seedless Wheat",
            "crop_name": "Wheat",
            "category": "grains",
            "available_quantity": 500,
            "min_order_quantity": 10,
            "unit": "kg",
            "price_per_unit": 40.0,
        },
    )
    assert listing_res.status_code == 201
    listing_id = listing_res.get_json()["data"]["id"]

    ord_a = client.post(
        "/api/v1/marketplace/orders",
        headers=buyer_hdr,
        json={"items": [{"listing_id": listing_id, "quantity": 100}]},
    ).get_json()["data"]["id"]
    ord_b = client.post(
        "/api/v1/marketplace/orders",
        headers=buyer_hdr,
        json={"items": [{"listing_id": listing_id, "quantity": 50}]},
    ).get_json()["data"]["id"]

    # Outsider cannot generate invoice for another buyer's order
    assert (
        client.post(
            f"/api/v1/marketplace/orders/{ord_a}/invoice",
            headers=outsider_hdr,
            json={"supply_type": "intra_state"},
        ).status_code
        == 403
    )

    # Intra-state grain invoice: auto HSN 1001, 5% GST split 2.5% CGST + 2.5% SGST on 4000 -> 100 + 100
    inv_intra = client.post(
        f"/api/v1/marketplace/orders/{ord_a}/invoice",
        headers=seller_hdr,
        json={"supply_type": "intra_state", "seller_gstin": "27ABCDE1234F1Z5"},
    )
    assert inv_intra.status_code == 201
    d1 = inv_intra.get_json()["data"]
    assert d1["hsn_code"] == "1001"
    assert d1["taxable_amount"] == 4000.0
    assert d1["cgst_amount"] == 100.0
    assert d1["sgst_amount"] == 100.0
    assert d1["igst_amount"] == 0.0
    assert d1["grand_total_amount"] == 4200.0

    # Duplicate blocked
    assert (
        client.post(
            f"/api/v1/marketplace/orders/{ord_a}/invoice",
            headers=buyer_hdr,
            json={"supply_type": "intra_state"},
        ).status_code
        == 409
    )

    # Inter-state invoice: IGST 5% on 2000 -> 100 IGST
    inv_inter = client.post(
        f"/api/v1/marketplace/orders/{ord_b}/invoice",
        headers=buyer_hdr,
        json={"supply_type": "inter_state"},
    )
    assert inv_inter.status_code == 201
    d2 = inv_inter.get_json()["data"]
    assert d2["igst_amount"] == 100.0
    assert d2["cgst_amount"] == 0.0
    assert d2["grand_total_amount"] == 2100.0

    # Tenant isolation: outsider sees 0 invoices, buyer sees 2
    assert len(client.get("/api/v1/marketplace/invoices", headers=outsider_hdr).get_json()["data"]["items"]) == 0
    assert len(client.get("/api/v1/marketplace/invoices", headers=buyer_hdr).get_json()["data"]["items"]) == 2


def test_migration_0062_upgrade_downgrade(tmp_path, monkeypatch):
    from agrimind import create_app

    db_file = tmp_path / "mig_0062.sqlite"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    with isolated_app.app_context():
        command.upgrade(cfg, "20261208_0062")
        assert "marketplace_tax_invoices" in set(inspect(create_engine(db_url)).get_table_names())

        command.downgrade(cfg, "20261208_0061")
        assert "marketplace_tax_invoices" not in set(inspect(create_engine(db_url)).get_table_names())

        command.upgrade(cfg, "20261208_0062")
        assert "marketplace_tax_invoices" in set(inspect(create_engine(db_url)).get_table_names())
