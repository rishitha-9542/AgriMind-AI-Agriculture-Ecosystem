"""Integration tests for Dairy, Livestock & Integrated Mixed-Farming endpoints."""


def test_livestock_herd_milk_ration_and_vet_workflow(client, make_user, auth_headers):
    farmer = make_user("dairy_farmer@agrimind.test", role_name="farmer", full_name="Dairy Farmer")
    headers = auth_headers(farmer["email"], farmer["password"])["headers"]

    f_resp = client.post(
        "/api/v1/farms",
        headers=headers,
        json={"name": "Gokul Dairy Farm", "district": "Anand", "state": "Gujarat", "total_area_acres": 15},
    )
    farm_id = f_resp.get_json()["data"]["id"]

    h_resp = client.post(
        "/api/v1/livestock/herds",
        headers=headers,
        json={"farm_id": farm_id, "species": "cattle", "breed": "Gir", "head_count": 12, "lactating_count": 8},
    )
    assert h_resp.status_code == 201
    herd_id = h_resp.get_json()["data"]["id"]

    m_resp = client.post(
        "/api/v1/livestock/milk-logs",
        headers=headers,
        json={"herd_id": herd_id, "log_date": "2026-12-08", "liters_produced": 110, "fat_pct": 4.8, "snf_pct": 8.7},
    )
    assert m_resp.status_code == 201
    assert m_resp.get_json()["data"]["gross_revenue_inr"] > 4500
    assert m_resp.get_json()["data"]["manure_compost_kg"] == 72.0

    r_resp = client.post(
        "/api/v1/livestock/rations",
        headers=headers,
        json={"herd_id": herd_id, "green_fodder_kg_head": 22, "dry_fodder_kg_head": 5, "concentrate_kg_head": 3.5},
    )
    assert r_resp.status_code == 201
    assert r_resp.get_json()["data"]["ration_status"] == "balanced"

    v_resp = client.post(
        "/api/v1/livestock/vet-events",
        headers=headers,
        json={"herd_id": herd_id, "event_type": "vaccination", "protocol_name": "FMD Booster", "event_date": "2026-12-08", "animals_treated": 12},
    )
    assert v_resp.status_code == 201
