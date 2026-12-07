"""Phase 3 PR 6 integration tests: Crop water requirement engine, rainfall offset, and plot defaults."""


def test_crop_water_requirement_calculation_and_rainfall_offset(client, make_user, auth_headers):
    make_user("cwr.farmer@example.com", role_name="farmer", full_name="CWR Farmer")
    make_user("cwr.other@example.com", role_name="farmer", full_name="Other Farmer")

    farmer_hdr = auth_headers("cwr.farmer@example.com")["headers"]
    other_hdr = auth_headers("cwr.other@example.com")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=farmer_hdr,
        json={"name": "Hydro Farm", "total_area_acres": 10.0, "district": "Indore", "state": "Madhya Pradesh"},
    ).get_json()["data"]["id"]

    plot_id = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=farmer_hdr,
        json={
            "name": "Soybean Strip",
            "area_acres": 2.5,
            "soil_type": "Black Cotton",
            "irrigation_type": "Drip",
            "current_crop": "Soybean",
        },
    ).get_json()["data"]["id"]

    # Calculate linked to plot -> auto-fills Soybean, 2.5 acres, Black Cotton, Drip
    dry_res = client.post(
        "/api/v1/irrigation/water-requirement",
        headers=farmer_hdr,
        json={
            "plot_id": plot_id,
            "growth_stage": "mid_season",
            "temp_min_c": 22.0,
            "temp_max_c": 36.0,
            "humidity_pct": 45.0,
            "rainfall_mm_day": 0.0,
        },
    )
    assert dry_res.status_code == 200
    dry = dry_res.get_json()["data"]
    assert dry["crop_name"] == "Soybean"
    assert dry["area_acres"] == 2.5
    assert dry["crop_coefficient_kc"] == 1.15
    assert dry["application_efficiency_pct"] == 90.0
    assert dry["net_irrigation_mm_day"] > 0
    assert dry["recommended_liters_per_event"] > 0

    # Flood efficiency is lower -> requires more gross water than Drip for identical net demand
    flood_res = client.post(
        "/api/v1/irrigation/water-requirement",
        headers=farmer_hdr,
        json={
            "crop_name": "Soybean",
            "growth_stage": "mid_season",
            "area_acres": 2.5,
            "soil_type": "Black Cotton",
            "irrigation_method": "Flood",
            "temp_min_c": 22.0,
            "temp_max_c": 36.0,
            "humidity_pct": 45.0,
            "rainfall_mm_day": 0.0,
        },
    )
    assert flood_res.status_code == 200
    flood = flood_res.get_json()["data"]
    assert flood["gross_irrigation_mm_day"] > dry["gross_irrigation_mm_day"]

    # Heavy rain eliminates daily irrigation demand
    rain_res = client.post(
        "/api/v1/irrigation/water-requirement",
        headers=farmer_hdr,
        json={
            "plot_id": plot_id,
            "rainfall_mm_day": 25.0,
            "temp_min_c": 21.0,
            "temp_max_c": 28.0,
            "humidity_pct": 85.0,
        },
    )
    assert rain_res.status_code == 200
    rain = rain_res.get_json()["data"]
    assert rain["net_irrigation_mm_day"] == 0.0
    assert rain["recommended_daily_liters"] == 0.0

    # Cross-farmer plot access denied
    assert (
        client.post(
            "/api/v1/irrigation/water-requirement",
            headers=other_hdr,
            json={"plot_id": plot_id},
        ).status_code
        == 403
    )
