"""Phase 4 PR 25 integration tests: Cross-module Advanced Analytics, Dashboard Phase 4 KPIs, and CSV Export."""

from datetime import date


def test_analytics_overview_farm_performance_dashboard_and_csv(client, make_user, auth_headers):
    make_user("ana.farmer@example.com", role_name="farmer", full_name="Analytics Farmer")
    hdr = auth_headers("ana.farmer@example.com")["headers"]

    # Create a farm & plot
    farm_res = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={
            "name": "Green Valley Analytics Farm",
            "district": "Pune",
            "state": "Maharashtra",
            "total_area_acres": 12.0,
            "primary_water_source": "drip_tank",
            "ownership_type": "owned",
        },
    )
    assert farm_res.status_code == 201
    farm_id = farm_res.get_json()["data"]["id"]

    # Record income and expense entries via Finance API
    inc = client.post(
        "/api/v1/finance/transactions",
        headers=hdr,
        json={
            "farm_id": farm_id,
            "entry_type": "income",
            "category": "harvest_sale",
            "crop_name": "Wheat",
            "season": "Rabi 2026",
            "transaction_date": date.today().isoformat(),
            "amount": 50000,
        },
    )
    assert inc.status_code == 201
    exp = client.post(
        "/api/v1/finance/transactions",
        headers=hdr,
        json={
            "farm_id": farm_id,
            "entry_type": "expense",
            "category": "seeds",
            "crop_name": "Wheat",
            "season": "Rabi 2026",
            "transaction_date": date.today().isoformat(),
            "amount": 20000,
        },
    )
    assert exp.status_code == 201

    # Verify cross-module analytics overview
    ov_res = client.get("/api/v1/analytics/overview", headers=hdr)
    assert ov_res.status_code == 200
    ov = ov_res.get_json()["data"]
    assert ov["farms"]["total_farms"] == 1
    assert ov["finance"]["total_income"] == 50000.0
    assert ov["finance"]["total_expense"] == 20000.0
    assert ov["finance"]["net_profit"] == 30000.0
    assert ov["finance"]["roi_pct"] == 150.0

    # Verify farm performance breakdown
    perf_res = client.get("/api/v1/analytics/farm-performance", headers=hdr)
    assert perf_res.status_code == 200
    perf = perf_res.get_json()["data"]
    assert len(perf) == 1
    assert perf[0]["farm_name"] == "Green Valley Analytics Farm"
    assert perf[0]["net_profit"] == 30000.0

    # Verify integrated dashboard summary exposes phase4_kpis
    dash_res = client.get("/api/v1/dashboard/summary", headers=hdr)
    assert dash_res.status_code == 200
    assert dash_res.get_json()["data"]["phase4_kpis"]["finance_net_profit"] == 30000.0

    # Verify CSV export
    csv_res = client.get("/api/v1/analytics/export.csv", headers=hdr)
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.content_type
    body = csv_res.get_data(as_text=True)
    assert "Green Valley Analytics Farm" in body
    assert "30000.0" in body
