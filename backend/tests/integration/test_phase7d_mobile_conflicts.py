"""Integration tests for Phase 7D PR #91: Offline Field Capture Conflict Detection & Resolution."""


def test_mobile_offline_conflict_detection_and_resolution(client, make_user, auth_headers):
    make_user("mob7d.farmer@farm.test", role_name="farmer")
    make_user("mob7d.other@farm.test", role_name="farmer")
    hdr = auth_headers("mob7d.farmer@farm.test")["headers"]
    other_hdr = auth_headers("mob7d.other@farm.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "Offline Conflict Plot Farm", "district": "Satara", "state": "Maharashtra", "total_area_acres": 7.0},
    ).get_json()["data"]["id"]
    plot_id = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=hdr,
        json={"name": "Mob Plot 1", "area_acres": 3.0, "soil_type": "Loamy", "irrigation_type": "Drip"},
    ).get_json()["data"]["id"]

    # Sync with stale expected_plot_updated_at triggers conflict_pending
    sync = client.post(
        "/api/v1/dashboard/mobile-sync",
        headers=hdr,
        json={
            "device_label": "Android Offline Unit",
            "batch_uuid": "BATCH-CONF-001",
            "items": [
                {
                    "offline_client_id": "CLI-CONF-1",
                    "farm_id": farm_id,
                    "plot_id": plot_id,
                    "capture_type": "irrigation_log",
                    "expected_plot_updated_at": "2020-01-01T00:00:00",
                    "payload": {"volume_liters": 500, "duration_minutes": 45, "notes": "Delayed field irrigation log"},
                },
                {
                    "offline_client_id": "CLI-CONF-2",
                    "farm_id": farm_id,
                    "plot_id": plot_id,
                    "capture_type": "crop_health_note",
                    "expected_plot_updated_at": "2020-01-01T00:00:00",
                    "payload": {"notes": "Leaf curl check"},
                },
            ],
        },
    )
    assert sync.status_code == 200
    results = sync.get_json()["data"]["results"]
    assert all(r["sync_status"] == "conflict_pending" for r in results)

    cap1_id = results[0]["id"]
    cap2_id = results[1]["id"]

    # RBAC prevents another user from resolving
    assert (
        client.post(
            f"/api/v1/dashboard/mobile-captures/{cap1_id}/resolve-conflict",
            headers=other_hdr,
            json={"resolution": "accept_client"},
        ).status_code
        == 403
    )

    # Accept client override applies irrigation log
    res_client = client.post(
        f"/api/v1/dashboard/mobile-captures/{cap1_id}/resolve-conflict",
        headers=hdr,
        json={"resolution": "accept_client"},
    )
    assert res_client.status_code == 200
    assert res_client.get_json()["data"]["sync_status"] == "conflict_resolved_client"
    assert res_client.get_json()["data"]["target_entity_type"] == "WaterConsumptionLog"

    # Keep server discards second capture delta
    res_server = client.post(
        f"/api/v1/dashboard/mobile-captures/{cap2_id}/resolve-conflict",
        headers=hdr,
        json={"resolution": "keep_server"},
    )
    assert res_server.status_code == 200
    assert res_server.get_json()["data"]["sync_status"] == "conflict_kept_server"
