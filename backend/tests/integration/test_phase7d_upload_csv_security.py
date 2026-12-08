"""Phase 7D PR #89: Upload Magic-Byte, Path-Traversal & Cross-Exporter CSV Injection Security Tests."""

import io
import pytest
from werkzeug.datastructures import FileStorage

from agrimind.common.errors import ApiError
from agrimind.common.security import resolve_safe_upload_path, sanitize_csv_cell, save_lab_report_file


def test_upload_magic_bytes_and_path_traversal_containment(app, tmp_path):
    with app.app_context():
        # Valid PNG passes
        png_stream = io.BytesIO(b"\x89PNG\r\n\x1a\n" + b"\x00" * 32)
        png_fs = FileStorage(stream=png_stream, filename="../../evil.png", content_type="image/png")
        stored, orig, mime, sz = save_lab_report_file(png_fs)
        assert stored.endswith(".png")
        assert "/" not in stored and ".." not in stored
        assert mime == "image/png"
        assert sz == 40

        # Spoofed EXE pretending to be PNG rejected by magic bytes
        exe_stream = io.BytesIO(b"MZ\x90\x00evil-binary")
        exe_fs = FileStorage(stream=exe_stream, filename="fake.png", content_type="image/png")
        with pytest.raises(ApiError) as exc_info:
            save_lab_report_file(exe_fs)
        assert exc_info.value.code == "INVALID_REPORT_FORMAT"

        # Path traversal attempts strictly blocked
        for bad_path in ("../secret.txt", "..\\windows\\win.ini", "sub/file.png", "file\x00.png", ".."):
            with pytest.raises(ApiError):
                resolve_safe_upload_path(tmp_path, "lab_reports", bad_path)


def test_finance_and_enterprise_csv_formula_injection_neutralized(client, make_user, auth_headers):
    make_user("csvsec.admin@agrimind.test", role_name="admin")
    hdr = auth_headers("csvsec.admin@agrimind.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "CSV Audit Farm", "district": "Indore", "state": "MP", "total_area_acres": 5.0},
    ).get_json()["data"]["id"]

    # Insert transaction carrying Excel/Calc formula payloads in description & counterparty
    assert (
        client.post(
            "/api/v1/finance/transactions",
            headers=hdr,
            json={
                "farm_id": farm_id,
                "entry_type": "expense",
                "category": "seeds",
                "crop_name": "=HYPERLINK(\"http://evil\",\"Click\")",
                "season": "Rabi-2026",
                "transaction_date": "2026-12-08",
                "amount": 1200.0,
                "counterparty": "+cmd|'/C calc'!A0",
                "description": "@SUM(1+1)*cmd|'/C calc'!A0",
            },
        ).status_code
        == 201
    )

    csv_resp = client.get(f"/api/v1/finance/export.csv?farm_id={farm_id}", headers=hdr)
    assert csv_resp.status_code == 200
    body = csv_resp.get_data(as_text=True)
    assert "'=HYPERLINK" in body
    assert "'+cmd|" in body
    assert "'@SUM" in body
    assert sanitize_csv_cell("\tcmd") == "'\tcmd"
