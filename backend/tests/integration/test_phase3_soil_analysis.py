"""Phase 3 PR 3 integration tests: Soil health analysis, amendment planning, trends, and RBAC isolation."""


def test_plot_soil_health_analysis_amendments_and_trends(client, make_user, auth_headers):
    make_user("analysis.farmer@example.com", role_name="farmer", full_name="Analysis Farmer")
    make_user("analysis.other@example.com", role_name="farmer", full_name="Other Farmer")

    farmer_hdr = auth_headers("analysis.farmer@example.com")["headers"]
    other_hdr = auth_headers("analysis.other@example.com")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=farmer_hdr,
        json={"name": "Deccan Ridge Farm", "total_area_acres": 12.0, "district": "Pune", "state": "Maharashtra"},
    ).get_json()["data"]["id"]

    plot_id = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=farmer_hdr,
        json={
            "name": "Terrace North",
            "area_acres": 5.0,
            "soil_type": "Red",
            "irrigation_type": "Drip",
            "current_crop": "Wheat",
        },
    ).get_json()["data"]["id"]

    # Before any soil tests
    empty_res = client.get(f"/api/v1/soil/plots/{plot_id}/analysis", headers=farmer_hdr)
    assert empty_res.status_code == 200
    assert empty_res.get_json()["data"]["has_tests"] is False

    # Sample 1 (acidic, saline, low N/P/K/OC/Zn)
    res1 = client.post(
        "/api/v1/soil/tests",
        headers=farmer_hdr,
        json={
            "plot_id": plot_id,
            "sample_date": "2026-10-01",
            "nitrogen_kg_ha": 28.0,
            "phosphorus_kg_ha": 14.0,
            "potassium_kg_ha": 22.0,
            "ph": 5.1,
            "ec_ds_m": 3.4,
            "organic_carbon_pct": 0.38,
            "zinc_ppm": 0.42,
        },
    )
    assert res1.status_code == 201

    # Sample 2 (post-treatment improved levels)
    res2 = client.post(
        "/api/v1/soil/tests",
        headers=farmer_hdr,
        json={
            "plot_id": plot_id,
            "sample_date": "2026-11-15",
            "nitrogen_kg_ha": 45.0,
            "phosphorus_kg_ha": 26.0,
            "potassium_kg_ha": 30.0,
            "ph": 5.6,
            "ec_ds_m": 2.9,
            "organic_carbon_pct": 0.44,
            "zinc_ppm": 0.5,
        },
    )
    assert res2.status_code == 201

    # Analyze against wheat crop target
    analysis_res = client.get(f"/api/v1/soil/plots/{plot_id}/analysis?target_crop=wheat", headers=farmer_hdr)
    assert analysis_res.status_code == 200
    analysis = analysis_res.get_json()["data"]

    assert analysis["has_tests"] is True
    assert analysis["sample_count"] == 2
    assert analysis["target_crop"] == "wheat"
    assert 0 <= analysis["soil_health_index"] <= 100
    assert analysis["diagnostics"]["nitrogen"]["status"] == "deficient"
    assert analysis["diagnostics"]["ph"]["classification"] == "moderately_acidic"

    categories = {r["category"] for r in analysis["recommendations"]}
    assert {"ph_amendment", "salinity_management", "macronutrient_n", "macronutrient_p", "organic_matter", "micronutrient"}.issubset(
        categories
    )

    assert len(analysis["trend_points"]) == 2
    assert analysis["deltas_from_previous"]["nitrogen_kg_ha_delta"] == 17.0
    assert analysis["deltas_from_previous"]["ph_delta"] == 0.5

    # Overview includes plot needing attention
    overview_res = client.get("/api/v1/soil/overview", headers=farmer_hdr)
    assert overview_res.status_code == 200
    overview = overview_res.get_json()["data"]
    assert overview["total_soil_tests"] == 2
    assert overview["plots_tested"] == 1

    # Other farmer blocked from viewing plot analysis
    assert client.get(f"/api/v1/soil/plots/{plot_id}/analysis", headers=other_hdr).status_code == 403
