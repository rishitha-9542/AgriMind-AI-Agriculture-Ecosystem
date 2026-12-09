"""Integration tests for Nutrient Prescriptions, Pest IPM & Seed Certifications."""


def test_nutrient_blend_pest_ipm_and_seed_cert_workflow(client, make_user, auth_headers):
    farmer = make_user("agro_rx@agrimind.test", role_name="farmer", full_name="Agro Farmer")
    headers = auth_headers(farmer["email"], farmer["password"])["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=headers,
        json={"name": "Rx Farm", "district": "Indore", "state": "MP", "total_area_acres": 10},
    ).get_json()["data"]["id"]

    plot_id = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=headers,
        json={"name": "Block 1", "area_acres": 5, "soil_type": "Black Cotton", "irrigation_type": "Drip", "current_crop": "Wheat"},
    ).get_json()["data"]["id"]

    rx = client.post("/api/v1/agronomy-rx/nutrients", headers=headers, json={"plot_id": plot_id, "crop_name": "wheat", "target_yield_t_ha": 5.5})
    assert rx.status_code == 201
    assert rx.get_json()["data"]["total_product_kg"] > 0

    ipm = client.post("/api/v1/agronomy-rx/pest-ipm", headers=headers, json={"plot_id": plot_id, "pest_key": "fall_armyworm"})
    assert ipm.status_code == 201
    assert ipm.get_json()["data"]["cumulative_gdd"] > 0

    seed = client.post(
        "/api/v1/agronomy-rx/seed-certifications",
        headers=headers,
        json={"farm_id": farm_id, "crop": "wheat", "initial_germination_pct": 94, "moisture_pct": 10, "storage_temp_c": 18, "storage_days": 90},
    )
    assert seed.status_code == 201
    assert seed.get_json()["data"]["certified_viable"] is True
