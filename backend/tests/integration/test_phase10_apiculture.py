"""Integration tests for Apiculture Colonies, Pollination & Honey Grading."""


def test_apiculture_pollination_and_honey_agmark_workflow(client, make_user, auth_headers):
    farmer = make_user("api_user@agrimind.test", role_name="farmer", full_name="Apiary Grower")
    headers = auth_headers(farmer["email"], farmer["password"])["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=headers,
        json={"name": "Blossom Orchard", "district": "Shimla", "state": "HP", "total_area_acres": 14},
    ).get_json()["data"]["id"]

    col = client.post(
        "/api/v1/apiculture/colonies",
        headers=headers,
        json={"farm_id": farm_id, "box_count": 15, "varroa_mite_pct": 1.1},
    )
    assert col.status_code == 201
    col_id = col.get_json()["data"]["id"]

    pol = client.post(
        "/api/v1/apiculture/pollination",
        headers=headers,
        json={"colony_id": col_id, "target_crop": "apple", "hives_deployed": 10},
    )
    assert pol.status_code == 201
    assert pol.get_json()["data"]["estimated_yield_boost_pct"] == 40.0

    lot = client.post(
        "/api/v1/apiculture/honey-lots",
        headers=headers,
        json={"colony_id": col_id, "quantity_kg": 80, "moisture_pct": 18.5, "hmf_mg_kg": 10.0},
    )
    assert lot.status_code == 201
    assert lot.get_json()["data"]["agmark_grade"] == "AGMARK Special"
