"""Integration tests for Phase 7A PR #59: Soil-Health Trend Intelligence & Depletion Velocity."""


def test_soil_trend_intelligence_regression_slopes_and_rbac(client, make_user, auth_headers):
    make_user("soil.trend@farm.test", role_name="farmer")
    make_user("intruder@farm.test", role_name="farmer")
    hdr = auth_headers("soil.trend@farm.test")["headers"]
    other_hdr = auth_headers("intruder@farm.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "Degrading Ridge Farm", "district": "Amravati", "state": "Maharashtra", "total_area_acres": 8.0},
    ).get_json()["data"]["id"]

    plot_id = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=hdr,
        json={"name": "Slope Strip A", "area_acres": 4.0, "soil_type": "Black Cotton", "irrigation_type": "Drip"},
    ).get_json()["data"]["id"]

    # Record 3 chronological tests showing Nitrogen depletion & rising Salinity EC
    samples = [
        ("2026-09-01", 95, 42, 65, 6.6, 0.9, 0.78),
        ("2026-10-15", 72, 40, 62, 6.2, 1.5, 0.68),
        ("2026-12-01", 48, 39, 58, 5.8, 2.3, 0.56),
    ]
    for sdate, n, p, k, ph, ec, oc in samples:
        res = client.post(
            "/api/v1/soil/tests",
            headers=hdr,
            json={
                "plot_id": plot_id,
                "sample_date": sdate,
                "nitrogen_kg_ha": n,
                "phosphorus_kg_ha": p,
                "potassium_kg_ha": k,
                "ph": ph,
                "ec_ds_m": ec,
                "organic_carbon_pct": oc,
            },
        )
        assert res.status_code == 201

    intel = client.get(f"/api/v1/soil/plots/{plot_id}/trend-intelligence", headers=hdr)
    assert intel.status_code == 200
    data = intel.get_json()["data"]
    assert data["sample_count"] == 3
    assert data["trajectory_score"] < 70.0
    assert data["trajectory_status"] in ("watch", "degrading")
    assert any("Nitrogen depletion" in w for w in data["early_warnings"])
    assert any("Salinity rising" in w for w in data["early_warnings"])

    n_trend = next(m for m in data["metric_trends"] if m["metric"] == "nitrogen_kg_ha")
    assert n_trend["direction"] == "declining"
    assert n_trend["slope_per_30d"] < -10.0

    # Unauthorized user gets 403
    assert client.get(f"/api/v1/soil/plots/{plot_id}/trend-intelligence", headers=other_hdr).status_code == 403
