"""Integration tests for Export Biosecurity, MRL Testing & Phytosanitary Certificates."""

from datetime import date, timedelta


def test_phi_lock_mrl_pass_fail_and_phytosanitary_issuance(client, make_user, auth_headers):
    farmer = make_user("export_user@agrimind.test", role_name="farmer", full_name="Export Grower")
    headers = auth_headers(farmer["email"], farmer["password"])["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=headers,
        json={"name": "EuroGrape Estate", "district": "Nashik", "state": "Maharashtra", "total_area_acres": 15},
    ).get_json()["data"]["id"]

    plot_id = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=headers,
        json={"name": "Export Block", "area_acres": 6, "soil_type": "Red", "irrigation_type": "Drip", "current_crop": "Grapes"},
    ).get_json()["data"]["id"]

    # Cleared PHI spray (sprayed 30 days ago, PHI 14 days)
    past_spray = (date.today() - timedelta(days=30)).isoformat()
    phi = client.post(
        "/api/v1/export-compliance/phi-rules",
        headers=headers,
        json={"plot_id": plot_id, "active_ingredient": "Azoxystrobin", "spray_date": past_spray, "phi_days": 14},
    )
    assert phi.status_code == 201
    assert phi.get_json()["data"]["lock_status"] == "cleared"

    # Failing MRL blocks certificate
    fail_mrl = client.post(
        "/api/v1/export-compliance/mrl-tests",
        headers=headers,
        json={"plot_id": plot_id, "analytes": [{"ingredient": "Chlorpyrifos", "detected_ppm": 0.25, "mrl_limit_ppm": 0.01}]},
    )
    assert fail_mrl.status_code == 201
    assert fail_mrl.get_json()["data"]["compliance_result"] == "fail_exceeds_mrl"
    bad_cert = client.post(
        "/api/v1/export-compliance/certificates",
        headers=headers,
        json={"mrl_test_id": fail_mrl.get_json()["data"]["id"], "commodity": "Table Grapes", "consignment_tonnes": 12, "importing_country": "Netherlands"},
    )
    assert bad_cert.status_code == 400

    # Passing MRL issues SHA-256 certificate
    pass_mrl = client.post(
        "/api/v1/export-compliance/mrl-tests",
        headers=headers,
        json={"plot_id": plot_id, "analytes": [{"ingredient": "Azoxystrobin", "detected_ppm": 0.04, "mrl_limit_ppm": 2.0}]},
    )
    cert = client.post(
        "/api/v1/export-compliance/certificates",
        headers=headers,
        json={"mrl_test_id": pass_mrl.get_json()["data"]["id"], "commodity": "Table Grapes", "consignment_tonnes": 12, "importing_country": "Netherlands"},
    )
    assert cert.status_code == 201
    assert len(cert.get_json()["data"]["dossier_sha256"]) == 64
