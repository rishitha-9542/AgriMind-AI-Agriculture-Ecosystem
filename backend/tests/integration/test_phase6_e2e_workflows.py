"""End-to-end workflow test validating interoperability across all Phase 6 modules (migrations 0029..0048)."""


def test_phase6_cross_domain_e2e_journey(client, make_user, auth_headers):
    make_user("e2e.farmer@agrimind.test", role_name="farmer")
    make_user("e2e.admin@agrimind.test", role_name="admin")
    f_hdr = auth_headers("e2e.farmer@agrimind.test")["headers"]
    a_hdr = auth_headers("e2e.admin@agrimind.test")["headers"]

    # 1. Core Farm & Plot baseline
    farm_id = client.post(
        "/api/v1/farms",
        headers=f_hdr,
        json={"name": "Integrated Phase6 Farm", "district": "Nashik", "state": "Maharashtra", "total_area_acres": 16.0},
    ).get_json()["data"]["id"]
    plot_id = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=f_hdr,
        json={
            "name": "Block One",
            "area_acres": 6.0,
            "soil_type": "Black Cotton",
            "irrigation_type": "Drip",
            "current_crop": "Wheat",
        },
    ).get_json()["data"]["id"]

    # 2. IoT Device & Weather Advisory
    dev_res = client.post(
        "/api/v1/iot/devices",
        headers=f_hdr,
        json={"farm_id": farm_id, "plot_id": plot_id, "device_uid": "E2E-NODE-01", "name": "Probe 1", "device_type": "weather_node"},
    )
    assert dev_res.status_code == 201
    assert (
        client.post(
            "/api/v1/weather/advisories",
            headers=f_hdr,
            json={
                "farm_id": farm_id,
                "plot_id": plot_id,
                "advisory_type": "heatwave_alert",
                "severity": "critical",
                "valid_from": "2026-12-08",
                "valid_until": "2026-12-10",
                "headline": "E2E Heatwave Alert",
                "recommended_action": "Increase drip frequency.",
            },
        ).status_code
        == 201
    )

    # 3. Carbon Practice -> Credit Batch -> Operations Calendar -> Harvest Readiness
    assert (
        client.post(
            "/api/v1/sustainability/carbon/practices",
            headers=f_hdr,
            json={"farm_id": farm_id, "plot_id": plot_id, "practice_type": "no_till", "area_acres": 6.0, "duration_months": 12},
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/v1/sustainability/carbon/batches/mint",
            headers=f_hdr,
            json={"farm_id": farm_id},
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/v1/operations/calendar/generate",
            headers=f_hdr,
            json={"plot_id": plot_id, "crop_name": "wheat", "sowing_date": "2026-08-01"},
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/v1/operations/harvest-readiness/evaluate",
            headers=f_hdr,
            json={"plot_id": plot_id, "crop_name": "wheat", "sowing_date": "2026-08-01", "evaluation_date": "2026-12-08"},
        ).status_code
        == 201
    )

    # 4. Storage Lot + Certified Quality Assay -> Custody Chain Verified
    lot = client.post(
        "/api/v1/marketplace/storage-lots",
        headers=f_hdr,
        json={
            "farm_id": farm_id,
            "warehouse_name": "Nashik Silo",
            "crop_name": "Wheat",
            "storage_mode": "cold_room",
            "quantity_kg": 3000,
            "target_temp_c": 12.0,
            "current_temp_c": 12.1,
            "humidity_pct": 50.0,
            "stored_at": "2026-12-08",
        },
    ).get_json()["data"]
    assert (
        client.post(
            "/api/v1/quality/assays",
            headers=f_hdr,
            json={"farm_id": farm_id, "lot_id": lot["id"], "crop_name": "Wheat", "moisture_pct": 11.5},
        ).status_code
        == 201
    )

    # 5. Offline Mobile Field Capture Sync + Unified Notification Sync + Automation Rule
    assert (
        client.post(
            "/api/v1/dashboard/mobile-sync",
            headers=f_hdr,
            json={
                "batch_uuid": "E2E-MOB-1",
                "items": [
                    {
                        "offline_client_id": "e2e-cap-1",
                        "farm_id": farm_id,
                        "plot_id": plot_id,
                        "capture_type": "crop_health_note",
                        "payload": {"notes": "E2E field inspection ok"},
                    }
                ],
            },
        ).status_code
        == 200
    )
    sync = client.post("/api/v1/notifications/sync-alerts", headers=f_hdr, json={})
    assert sync.status_code == 200
    assert sync.get_json()["data"]["created_total"] >= 1

    # 6. Admin Governance Diagnostics + Cross-Domain Executive Pulse
    diag = client.post("/api/v1/reports/governance/diagnostics", headers=a_hdr, json={})
    assert diag.status_code == 201

    pulse = client.get("/api/v1/dashboard/executive-pulse", headers=f_hdr)
    assert pulse.status_code == 200
    p_data = pulse.get_json()["data"]
    assert p_data["iot_devices_total"] == 1
    assert p_data["active_weather_advisories"] == 1
    assert p_data["carbon_net_tco2e"] > 0
    assert p_data["open_field_tasks"] == 6
    assert p_data["quality_assays_total"] == 1
    assert p_data["mobile_synced_captures"] == 1

    insights = client.get("/api/v1/dashboard/executive-insights", headers=f_hdr)
    assert insights.status_code == 200
    i_data = insights.get_json()["data"]
    assert i_data["kpis"]["carbon_net_tco2e"] > 0
    assert len(i_data["recommendations"]) >= 1
