"""Phase 3 PR 10 integration tests: Inventory analytics and Dashboard Phase 3 KPIs."""


def test_inventory_analytics_and_dashboard_phase3_kpis(client, make_user, auth_headers):
    make_user("p3dash.farmer@example.com", role_name="farmer", full_name="Phase3 Dash Farmer")
    hdr = auth_headers("p3dash.farmer@example.com")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "Integrated Farm", "total_area_acres": 25.0, "district": "Belgaum", "state": "Karnataka"},
    ).get_json()["data"]["id"]

    plot_id = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=hdr,
        json={"name": "Sugarcane East", "area_acres": 8.0, "soil_type": "Black Cotton", "irrigation_type": "Drip"},
    ).get_json()["data"]["id"]

    # Seed Soil, Irrigation, Inventory & Procurement records
    assert (
        client.post(
            "/api/v1/soil/tests",
            headers=hdr,
            json={
                "plot_id": plot_id,
                "sample_date": "2026-12-01",
                "nitrogen_kg_ha": 75,
                "phosphorus_kg_ha": 40,
                "potassium_kg_ha": 80,
                "ph": 6.8,
            },
        ).status_code
        == 201
    )

    assert (
        client.post(
            "/api/v1/irrigation/schedules",
            headers=hdr,
            json={
                "plot_id": plot_id,
                "title": "Drip Belt 1",
                "irrigation_method": "Drip",
                "frequency": "daily",
                "start_date": "2026-12-05",
                "planned_liters": 5000,
            },
        ).status_code
        == 201
    )

    assert (
        client.post(
            "/api/v1/irrigation/logs",
            headers=hdr,
            json={
                "plot_id": plot_id,
                "irrigated_date": "2026-12-05",
                "water_source": "borewell",
                "volume_liters": 4800,
                "duration_minutes": 60,
            },
        ).status_code
        == 201
    )

    client.post(
        "/api/v1/inventory/seeds",
        headers=hdr,
        json={
            "farm_id": farm_id,
            "crop_name": "Wheat",
            "variety_name": "HD-2967",
            "batch_number": "WH-1",
            "quantity_on_hand": 5.0,
            "reorder_level": 10.0,
            "unit_cost": 100.0,
        },
    )

    client.post(
        "/api/v1/inventory/fertilizers",
        headers=hdr,
        json={
            "farm_id": farm_id,
            "product_name": "NPK 19-19-19",
            "category": "npk_complex",
            "batch_number": "NPK-7",
            "quantity_on_hand": 50.0,
            "reorder_level": 10.0,
            "unit_cost": 40.0,
        },
    )

    sup_id = client.post(
        "/api/v1/inventory/suppliers",
        headers=hdr,
        json={"farm_id": farm_id, "name": "Apex Suppliers"},
    ).get_json()["data"]["id"]

    client.post(
        "/api/v1/inventory/purchase-orders",
        headers=hdr,
        json={
            "farm_id": farm_id,
            "supplier_id": sup_id,
            "order_date": "2026-12-07",
            "items": [{"item_type": "other", "item_name": "Drip Emitters", "quantity": 100, "unit_price": 12}],
        },
    )

    analytics = client.get("/api/v1/inventory/analytics", headers=hdr).get_json()["data"]
    assert analytics["seed_valuation"] == 500.0
    assert analytics["fertilizer_valuation"] == 2000.0
    assert analytics["total_inventory_value"] == 2500.0
    assert analytics["low_stock_count"] == 1
    assert analytics["open_purchase_orders"] == 1

    dash = client.get("/api/v1/dashboard/summary", headers=hdr).get_json()["data"]
    p3 = dash["phase3_kpis"]
    assert p3["soil_tests_total"] == 1
    assert p3["active_irrigation_schedules"] == 1
    assert p3["water_liters_logged"] == 4800.0
    assert p3["inventory_total_value"] == 2500.0
    assert p3["inventory_alerts_count"] == 1
    assert p3["open_purchase_orders"] == 1
