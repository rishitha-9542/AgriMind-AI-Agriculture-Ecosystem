"""Integration tests for Soil Microbiome, Biofertilizer & Compost Curing."""


def test_microbiome_assay_inoculation_and_compost_curing(client, make_user, auth_headers):
    farmer = make_user("mb_user@agrimind.test", role_name="farmer", full_name="Microbe Grower")
    headers = auth_headers(farmer["email"], farmer["password"])["headers"]
    farm_id = client.post(
        "/api/v1/farms",
        headers=headers,
        json={"name": "Living Soil Farm", "district": "Udaipur", "state": "Rajasthan", "total_area_acres": 12},
    ).get_json()["data"]["id"]
    plot_id = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=headers,
        json={"name": "Bio Plot", "area_acres": 4, "soil_type": "Loamy", "irrigation_type": "Drip"},
    ).get_json()["data"]["id"]

    a = client.post(
        "/api/v1/microbiome/assays",
        headers=headers,
        json={"plot_id": plot_id, "microbial_biomass_c_mg_kg": 420, "soil_respiration_co2_ppm": 165, "fungal_bacterial_ratio": 1.1, "mycorrhiza_colonization_pct": 52},
    )
    assert a.status_code == 201
    assert a.get_json()["data"]["health_tier"] == "regenerative_thriving"

    ino = client.post(
        "/api/v1/microbiome/inoculations",
        headers=headers,
        json={"plot_id": plot_id, "inoculant_strain": "Rhizobium + PSB", "dosage_ml_or_g_per_acre": 250},
    )
    assert ino.status_code == 201
    assert ino.get_json()["data"]["estimated_n_fixation_kg_ha"] == 42.0

    cmp = client.post(
        "/api/v1/microbiome/compost-batches",
        headers=headers,
        json={"farm_id": farm_id, "feedstock_blend": "Cow dung + paddy straw", "tonnes_input": 8.0, "current_cn_ratio": 15.5, "peak_core_temp_c": 61.0, "thermophilic_days": 6},
    )
    assert cmp.status_code == 201
    assert cmp.get_json()["data"]["maturity_status"] == "mature_pathogen_free"
