"""Phase 3 PR 2 integration tests: Laboratory report upload, verification, attachment security, and migration 0004."""

from io import BytesIO
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def _seed_plot_and_soil_test(client, farmer_hdr):
    farm_res = client.post(
        "/api/v1/farms",
        headers=farmer_hdr,
        json={"name": "Sunrise Acres", "total_area_acres": 10.0, "district": "Nashik", "state": "Maharashtra"},
    )
    assert farm_res.status_code == 201
    farm_id = farm_res.get_json()["data"]["id"]

    plot_res = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=farmer_hdr,
        json={"name": "Plot Alpha", "area_acres": 4.0, "soil_type": "Alluvial", "irrigation_type": "Drip"},
    )
    assert plot_res.status_code == 201
    plot_id = plot_res.get_json()["data"]["id"]

    soil_res = client.post(
        "/api/v1/soil/tests",
        headers=farmer_hdr,
        json={
            "plot_id": plot_id,
            "sample_date": "2026-12-01",
            "nitrogen_kg_ha": 58.0,
            "phosphorus_kg_ha": 36.0,
            "potassium_kg_ha": 70.0,
            "ph": 6.6,
        },
    )
    assert soil_res.status_code == 201
    return farm_id, plot_id, soil_res.get_json()["data"]["id"]


def test_lab_report_upload_verify_download_and_isolation(client, make_user, auth_headers):
    make_user("lab.farmer@example.com", role_name="farmer", full_name="Lab Farmer")
    make_user("lab.agro@example.com", role_name="agronomist", full_name="Lab Agronomist")
    make_user("lab.other@example.com", role_name="farmer", full_name="Other Farmer")

    farmer_hdr = auth_headers("lab.farmer@example.com")["headers"]
    agro_hdr = auth_headers("lab.agro@example.com")["headers"]
    other_hdr = auth_headers("lab.other@example.com")["headers"]

    _farm_id, plot_id, soil_test_id = _seed_plot_and_soil_test(client, farmer_hdr)

    # Reject invalid binary format
    bad_upload = client.post(
        "/api/v1/soil/lab-reports",
        headers=farmer_hdr,
        data={
            "plot_id": str(plot_id),
            "lab_name": "Regional Soil Lab",
            "report_date": "2026-12-03",
            "attachment": (BytesIO(b"MZ_FAKE_EXE"), "report.pdf"),
        },
        content_type="multipart/form-data",
    )
    assert bad_upload.status_code == 400
    assert bad_upload.get_json()["code"] == "INVALID_REPORT_FORMAT"

    # Valid PDF upload linked to soil test
    pdf_bytes = b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\n%%EOF"
    create_res = client.post(
        "/api/v1/soil/lab-reports",
        headers=farmer_hdr,
        data={
            "plot_id": str(plot_id),
            "soil_test_id": str(soil_test_id),
            "lab_name": "ICAR Certified Soil Lab",
            "lab_accreditation_no": "NABL-9921",
            "technician_name": "Dr. Meera Rao",
            "report_date": "2026-12-03",
            "summary_findings": "Optimal NPK balance and neutral pH.",
            "attachment": (BytesIO(pdf_bytes), "soil_report_alpha.pdf"),
        },
        content_type="multipart/form-data",
    )
    assert create_res.status_code == 201
    report = create_res.get_json()["data"]
    report_id = report["id"]
    assert report["status"] == "pending"
    assert report["has_attachment"] is True
    assert report["original_filename"] == "soil_report_alpha.pdf"
    assert report["mime_type"] == "application/pdf"

    # Farmer can download attachment
    dl_res = client.get(f"/api/v1/soil/lab-reports/{report_id}/attachment", headers=farmer_hdr)
    assert dl_res.status_code == 200
    assert dl_res.data == pdf_bytes
    dl_res.close()

    # Unrelated farmer cannot read or download
    assert client.get(f"/api/v1/soil/lab-reports/{report_id}", headers=other_hdr).status_code == 403
    assert client.get(f"/api/v1/soil/lab-reports/{report_id}/attachment", headers=other_hdr).status_code == 403

    # Farmer cannot verify lab report (requires soil:verify)
    deny_verify = client.post(
        f"/api/v1/soil/lab-reports/{report_id}/verify",
        headers=farmer_hdr,
        json={"status": "verified", "verification_notes": "Self-approved"},
    )
    assert deny_verify.status_code == 403

    # Agronomist verifies lab report
    verify_res = client.post(
        f"/api/v1/soil/lab-reports/{report_id}/verify",
        headers=agro_hdr,
        json={"status": "verified", "verification_notes": "Calibration verified against regional standard."},
    )
    assert verify_res.status_code == 200
    verified = verify_res.get_json()["data"]
    assert verified["status"] == "verified"
    assert verified["verified_by_name"] == "Lab Agronomist"
    assert verified["verified_at"] is not None

    # List filter by status & search
    list_res = client.get(
        "/api/v1/soil/lab-reports?status=verified&search=ICAR",
        headers=farmer_hdr,
    )
    assert list_res.status_code == 200
    assert list_res.get_json()["data"]["pagination"]["total"] == 1

    # Delete removes DB record and file cleanly
    del_res = client.delete(f"/api/v1/soil/lab-reports/{report_id}", headers=farmer_hdr)
    assert del_res.status_code == 200


def test_lab_report_migration_0004_reversible(tmp_path, monkeypatch):
    from agrimind import create_app
    from agrimind.extensions import db

    db_file = tmp_path / "mig_0004.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "migrations" / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    monkeypatch.setattr("agrimind.config.TestingConfig.SQLALCHEMY_DATABASE_URI", db_url)
    isolated_app = create_app("testing")
    with isolated_app.app_context():
        engine = create_engine(db_url)
        command.upgrade(cfg, "20261207_0004")
        assert "soil_lab_reports" in inspect(engine).get_table_names()

        command.downgrade(cfg, "20261207_0003")
        tables_after = set(inspect(engine).get_table_names())
        assert "soil_lab_reports" not in tables_after
        assert "soil_tests" in tables_after

        command.upgrade(cfg, "head")
        engine.dispose()
        db.session.remove()
