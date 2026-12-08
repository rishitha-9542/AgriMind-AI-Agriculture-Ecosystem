"""Phase 7A End-to-End Integration Suite across PRs #56-#64 and Schema Parity."""

from scripts.verify_mysql_schema import EXPECTED_CORE_TABLES


def test_phase7a_expected_core_tables_parity():
    assert len(EXPECTED_CORE_TABLES) == 102
    for tbl in (
        "ml_model_health_snapshots",
        "crop_yield_forecasts",
        "ai_recommendation_feedbacks",
        "agronomic_anomaly_flags",
        "model_drift_reports",
    ):
        assert tbl in EXPECTED_CORE_TABLES


def test_phase7a_end_to_end_agronomy_intelligence_workflow(client, make_user, auth_headers):
    make_user("suite7a.farmer@farm.test", role_name="farmer")
    make_user("suite7a.admin@agrimind.test", role_name="admin")
    farmer_hdr = auth_headers("suite7a.farmer@farm.test")["headers"]
    admin_hdr = auth_headers("suite7a.admin@agrimind.test")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=farmer_hdr,
        json={"name": "Suite7A Valley", "district": "Pune", "state": "Maharashtra", "total_area_acres": 20.0},
    ).get_json()["data"]["id"]
    plot_id = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=farmer_hdr,
        json={"name": "Alpha Block", "area_acres": 6.0, "soil_type": "Black Cotton", "irrigation_type": "Drip"},
    ).get_json()["data"]["id"]

    # 1. Seed 4 soil samples with declining nitrogen & rising EC outlier
    for sdate, nitro, ec in [
        ("2026-08-01", 95, 1.0),
        ("2026-09-01", 88, 1.05),
        ("2026-10-01", 72, 1.1),
        ("2026-12-01", 50, 5.9),
    ]:
        assert (
            client.post(
                "/api/v1/soil/tests",
                headers=farmer_hdr,
                json={
                    "plot_id": plot_id,
                    "sample_date": sdate,
                    "nitrogen_kg_ha": nitro,
                    "phosphorus_kg_ha": 40,
                    "potassium_kg_ha": 55,
                    "ph": 6.5,
                    "ec_ds_m": ec,
                },
            ).status_code
            == 201
        )

    # 2. Soil trend intelligence
    trends = client.get(f"/api/v1/soil/plots/{plot_id}/trend-intelligence", headers=farmer_hdr)
    assert trends.status_code == 200
    assert trends.get_json()["data"]["sample_count"] == 4

    # 3. Explainable crop recommendation + explanation fetch + feedback loop
    rec_res = client.post(
        "/api/v1/ai/crop-recommend",
        headers=farmer_hdr,
        json={"nitrogen": 88, "phosphorus": 40, "potassium": 42, "ph": 6.5, "temperature_c": 24, "humidity_pct": 80, "rainfall_mm": 210, "farm_id": farm_id, "plot_id": plot_id},
    )
    assert rec_res.status_code == 201
    rec = rec_res.get_json()["data"]
    assert client.get(f"/api/v1/ai/crop-recommendations/{rec['id']}/explain", headers=farmer_hdr).status_code == 200
    assert (
        client.post(
            "/api/v1/ai/feedback",
            headers=farmer_hdr,
            json={"recommendation_id": rec["id"], "rating_1_to_5": 5, "adoption_status": "adopted", "actual_crop_grown": rec["recommended_crop"]},
        ).status_code
        == 201
    )

    # 4. Quantile yield forecast + anomaly scan + unified farm briefing
    assert client.post("/api/v1/ai/yield-forecasts", headers=farmer_hdr, json={"plot_id": plot_id, "crop_name": "Wheat"}).status_code == 201
    anom = client.post("/api/v1/ai/anomalies/scan", headers=farmer_hdr, json={"farm_id": farm_id})
    assert anom.status_code == 200
    assert anom.get_json()["data"]["new_flags_created"] >= 1

    briefing = client.get(f"/api/v1/ai/farms/{farm_id}/insights", headers=farmer_hdr)
    assert briefing.status_code == 200
    b_data = briefing.get_json()["data"]
    assert b_data["open_anomaly_count"] >= 1
    assert len(b_data["latest_forecasts"]) == 1
    assert len(b_data["latest_recommendations"]) == 1

    # 5. Admin model registry sync, health snapshot & PSI drift check
    assert client.post("/api/v1/ai/models/sync", headers=admin_hdr).status_code == 200
    models = client.get("/api/v1/ai/models", headers=admin_hdr).get_json()["data"]
    crop_model = next(m for m in models if m["task_type"] == "crop_recommendation" and m["is_active"])
    assert client.post(f"/api/v1/ai/models/{crop_model['id']}/health-snapshot", headers=admin_hdr, json={}).status_code == 201
    assert client.post(f"/api/v1/ai/models/{crop_model['id']}/drift-check", headers=admin_hdr, json={}).status_code == 201
