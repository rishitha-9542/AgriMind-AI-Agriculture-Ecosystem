"""Integration tests for Phase 7C PR #83: Unified ESG, Assay & Governance Compliance Exporter."""

from agrimind.services.enterprise_governance_service import EnterpriseGovernanceService


def test_unified_compliance_bundle_and_csv_sanitizer(client, make_user, auth_headers):
    make_user("comp.admin@farm.test", role_name="admin")
    make_user("comp.farmer@farm.test", role_name="farmer")
    admin_hdr = auth_headers("comp.admin@farm.test")["headers"]
    farmer_hdr = auth_headers("comp.farmer@farm.test")["headers"]

    # Farmer cannot access unified compliance exports
    assert client.get("/api/v1/reports/governance/unified-bundle", headers=farmer_hdr).status_code == 403
    assert client.get("/api/v1/reports/governance/unified-bundle.csv", headers=farmer_hdr).status_code == 403

    res = client.get("/api/v1/reports/governance/unified-bundle", headers=admin_hdr)
    assert res.status_code == 200
    d = res.get_json()["data"]
    assert "esg_carbon" in d
    assert "quality_assurance" in d
    assert "risk_and_finance" in d

    csv_res = client.get("/api/v1/reports/governance/unified-bundle.csv", headers=admin_hdr)
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["Content-Type"]
    body = csv_res.get_data(as_text=True)
    assert "total_minted_tco2e" in body
    assert "gst_invoices_issued" in body

    # CSV formula injection neutralization unit verification
    assert EnterpriseGovernanceService._sanitize_csv_cell("=SUM(A1:A2)") == "'=SUM(A1:A2)"
    assert EnterpriseGovernanceService._sanitize_csv_cell("+cmd|'/c calc'!A0") == "'+cmd|'/c calc'!A0"
    assert EnterpriseGovernanceService._sanitize_csv_cell("normal_tier") == "normal_tier"
