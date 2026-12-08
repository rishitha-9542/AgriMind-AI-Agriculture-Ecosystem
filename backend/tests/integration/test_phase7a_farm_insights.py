"""Integration tests for Phase 7A PR #64: Farm AI Insights Briefing Aggregation."""


def test_farm_ai_briefing_synthesis_and_rbac(client, make_user, auth_headers):
    make_user("brief.owner@farm.test", role_name="farmer")
    make_user("brief.other@farm.test", role_name="farmer")
    hdr = auth_headers("brief.owner@farm.test")["headers"]
    other_hdr = auth_headers("brief.other@farm.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "Briefing Estates", "district": "Satara", "state": "Maharashtra", "total_area_acres": 15.0},
    ).get_json()["data"]["id"]

    plot_id = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=hdr,
        json={"name": "Riverbend Plot", "area_acres": 6.0, "soil_type": "Alluvial", "irrigation_type": "Drip"},
    ).get_json()["data"]["id"]

    # Add 2 soil tests showing decline + generate a P10/P50/P90 yield forecast + district outbreak
    for sdate, n, ec in [("2026-10-01", 92, 0.9), ("2026-12-01", 52, 2.2)]:
        assert (
            client.post(
                "/api/v1/soil/tests",
                headers=hdr,
                json={
                    "plot_id": plot_id,
                    "sample_date": sdate,
                    "nitrogen_kg_ha": n,
                    "phosphorus_kg_ha": 40,
                    "potassium_kg_ha": 55,
                    "ph": 6.5,
                    "ec_ds_m": ec,
                },
            ).status_code
            == 201
        )

    assert (
        client.post(
            "/api/v1/ai/yield-forecasts",
            headers=hdr,
            json={"plot_id": plot_id, "crop_name": "Wheat", "irrigated": True},
        ).status_code
        == 201
    )

    assert (
        client.post(
            "/api/v1/ai/disease-intel/outbreaks",
            headers=hdr,
            json={
                "farm_id": farm_id,
                "district": "Satara",
                "state": "Maharashtra",
                "crop_name": "Wheat",
                "disease_name": "Stripe Rust",
                "confirmed_cases_count": 4,
            },
        ).status_code
        == 201
    )

    res = client.get(f"/api/v1/ai/farms/{farm_id}/insights", headers=hdr)
    assert res.status_code == 200
    data = res.get_json()["data"]
    assert data["farm_id"] == farm_id
    assert data["readiness_tier"] in ("monitor", "action_required")
    assert data["active_outbreak_count"] == 1
    assert len(data["latest_forecasts"]) == 1
    assert data["lowest_soil_trajectory_score"] is not None
    assert len(data["priority_actions"]) >= 1

    # Other farmer blocked with 403
    assert client.get(f"/api/v1/ai/farms/{farm_id}/insights", headers=other_hdr).status_code == 403
