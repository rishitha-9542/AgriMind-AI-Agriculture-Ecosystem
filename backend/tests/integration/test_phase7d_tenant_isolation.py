"""Phase 7D PR #88: Multi-Tenant Cross-Farm Data Isolation Audit across Core & Phase 6/7 Domains."""


def test_cross_tenant_farm_isolation_across_blueprints(client, make_user, auth_headers):
    make_user("tenant.a@farm.test", role_name="farmer")
    make_user("tenant.b@farm.test", role_name="farmer")
    hdr_a = auth_headers("tenant.a@farm.test")["headers"]
    hdr_b = auth_headers("tenant.b@farm.test")["headers"]

    # Tenant A provisions farm, plot, IoT device, soil test, weather obs, insurance policy, finance forecast, carbon log
    farm_a = client.post(
        "/api/v1/farms",
        headers=hdr_a,
        json={"name": "Tenant A Estate", "district": "Pune", "state": "Maharashtra", "total_area_acres": 14.0},
    ).get_json()["data"]["id"]
    plot_a = client.post(
        f"/api/v1/farms/{farm_a}/plots",
        headers=hdr_a,
        json={"name": "A-Plot-1", "area_acres": 4.0, "soil_type": "Black Cotton", "irrigation_type": "Drip"},
    ).get_json()["data"]["id"]

    dev_a = client.post(
        "/api/v1/iot/devices",
        headers=hdr_a,
        json={"farm_id": farm_a, "plot_id": plot_a, "device_uid": "TENANT-A-01", "name": "Sensor A", "device_type": "soil_moisture"},
    ).get_json()["data"]["id"]

    pol_a = client.post(
        "/api/v1/finance/insurance/policies",
        headers=hdr_a,
        json={
            "farm_id": farm_a,
            "insurer_name": "AIC",
            "scheme_name": "PMFBY",
            "crop_name": "Soybean",
            "sum_insured": 100000,
            "premium_amount": 5000,
            "farmer_premium_share": 1500,
            "start_date": "2026-11-01",
            "end_date": "2027-04-30",
        },
    ).get_json()["data"]["id"]

    fc_a = client.post(
        "/api/v1/finance/forecasts/generate",
        headers=hdr_a,
        json={"farm_id": farm_a, "forecast_name": "Tenant A Cashflow", "start_month": "2026-12", "horizon_months": 6, "opening_cash_balance": 20000},
    ).get_json()["data"]["id"]

    prac_a = client.post(
        "/api/v1/sustainability/carbon/practices",
        headers=hdr_a,
        json={"farm_id": farm_a, "practice_type": "no_till", "area_acres": 4.0, "duration_months": 12, "start_date": "2026-12-01", "soil_type": "Black Cotton"},
    ).get_json()["data"]["id"]

    task_a = client.post(
        "/api/v1/operations/tasks",
        headers=hdr_a,
        json={"farm_id": farm_a, "plot_id": plot_a, "title": "Private Scouting Task", "task_type": "scouting", "priority": "high", "due_date": "2026-12-20"},
    ).get_json()["data"]["id"]

    # 1. Tenant B must be blocked (403) from reading or mutating Tenant A's resources
    read_endpoints = [
        f"/api/v1/farms/{farm_a}",
        f"/api/v1/plots/{plot_a}",
        f"/api/v1/soil/plots/{plot_a}/trend-intelligence",
        f"/api/v1/ai/farms/{farm_a}/insights",
        f"/api/v1/ai/yield-forecasts?farm_id={farm_a}",
        f"/api/v1/finance/credit-scores?farm_id={farm_a}",
        f"/api/v1/finance/insurance/policies/{pol_a}/parametric-check",
        f"/api/v1/finance/forecasts/{fc_a}",
        f"/api/v1/sustainability/carbon/scorecard/{farm_a}",
        f"/api/v1/sustainability/carbon/transfers?farm_id={farm_a}",
    ]
    for url in read_endpoints:
        res = client.get(url, headers=hdr_b)
        assert res.status_code == 403, f"Cross-tenant read leak at {url}: got {res.status_code}"

    write_endpoints = [
        ("PUT", f"/api/v1/farms/{farm_a}", {"name": "Hijacked"}),
        ("POST", f"/api/v1/farms/{farm_a}/plots", {"name": "Evil Plot", "area_acres": 1.0, "soil_type": "Loamy", "irrigation_type": "Drip"}),
        ("POST", f"/api/v1/iot/devices/{dev_a}/calibrations", {"reference_reading": 20.0, "measured_reading": 18.0}),
        ("POST", "/api/v1/irrigation/smart-adjust", {"plot_id": plot_a}),
        ("POST", "/api/v1/irrigation/fertigation-runs", {"plot_id": plot_a, "recipe_name": "Evil", "target_ec_ds_m": 1.5, "target_ph": 6.5, "tank_volume_liters": 500}),
        ("POST", f"/api/v1/weather/farms/{farm_a}/extremes-scan", {}),
        ("POST", "/api/v1/finance/credit-scores", {"farm_id": farm_a}),
        ("POST", f"/api/v1/finance/insurance/farms/{farm_a}/parametric-audit", {"auto_file_claims": True}),
        ("POST", f"/api/v1/finance/forecasts/{fc_a}/hedge-plans", {"crop_name": "Soybean", "forward_lock_price_per_kg": 50, "expected_spot_price_per_kg": 52}),
        ("PATCH", f"/api/v1/sustainability/carbon/practices/{prac_a}/verify", {"notes": "Fake verify"}),
        ("PATCH", f"/api/v1/operations/tasks/{task_a}/status", {"status": "completed"}),
    ]
    for method, url, body in write_endpoints:
        res = client.open(url, method=method, headers=hdr_b, json=body)
        assert res.status_code == 403, f"Cross-tenant write leak at {method} {url}: got {res.status_code}"

    # 2. Collection list endpoints return empty lists for Tenant B (zero cross-tenant row leakage)
    assert client.get("/api/v1/farms", headers=hdr_b).get_json()["data"]["items"] == []
    assert client.get("/api/v1/finance/transactions", headers=hdr_b).get_json()["data"]["items"] == []
    assert client.get("/api/v1/sustainability/carbon/practices", headers=hdr_b).get_json()["data"]["items"] == []
    assert client.get("/api/v1/operations/tasks", headers=hdr_b).get_json()["data"]["items"] == []
