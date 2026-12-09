"""Integration tests for Farm Fixed Assets & Depreciation API."""


def test_fixed_asset_wdv_and_slm_depreciation(client, make_user, auth_headers):
    farmer = make_user("ast_user@agrimind.test", role_name="farmer", full_name="Asset Farmer")
    headers = auth_headers(farmer["email"], farmer["password"])["headers"]
    farm_id = client.post(
        "/api/v1/farms",
        headers=headers,
        json={"name": "Capital Farm", "district": "Hisar", "state": "Haryana", "total_area_acres": 20},
    ).get_json()["data"]["id"]

    a = client.post(
        "/api/v1/accounting/assets",
        headers=headers,
        json={"farm_id": farm_id, "asset_name": "50HP Tractor", "capex_cost_inr": 1000000, "depreciation_method": "WDV"},
    )
    assert a.status_code == 201
    aid = a.get_json()["data"]["id"]

    dep = client.post(f"/api/v1/accounting/assets/{aid}/depreciate", headers=headers, json={"wdv_rate_pct": 15.0})
    assert dep.status_code == 201
    assert dep.get_json()["data"]["depreciation_charge_inr"] == 150000.0
    assert dep.get_json()["data"]["closing_wdv_inr"] == 850000.0
