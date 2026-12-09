"""Integration tests for FPO Cooperative Governance, Share Equity & Dividends."""


def test_fpo_share_allotment_dividend_and_agm_vote(client, make_user, auth_headers):
    farmer = make_user("fpo_member@agrimind.test", role_name="farmer", full_name="FPO Farmer")
    headers = auth_headers(farmer["email"], farmer["password"])["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=headers,
        json={"name": "Sahyadri Farm", "district": "Pune", "state": "Maharashtra", "total_area_acres": 10},
    ).get_json()["data"]["id"]

    fpo_resp = client.post(
        "/api/v1/fpo/organizations",
        headers=headers,
        json={"name": "Sahyadri Farmers FPC", "district": "Pune", "state": "Maharashtra", "share_face_value_inr": 100},
    )
    assert fpo_resp.status_code == 201
    fpo_id = fpo_resp.get_json()["data"]["id"]

    share_resp = client.post(
        f"/api/v1/fpo/organizations/{fpo_id}/members",
        headers=headers,
        json={"farm_id": farm_id, "shares_held": 25, "patronage_volume_quintals": 140},
    )
    assert share_resp.status_code == 201
    assert share_resp.get_json()["data"]["paid_up_capital_inr"] == 2500.0

    div_resp = client.post(
        f"/api/v1/fpo/organizations/{fpo_id}/dividends",
        headers=headers,
        json={"fiscal_year": "FY2026-27", "surplus_pool_inr": 50000},
    )
    assert div_resp.status_code == 201
    assert div_resp.get_json()["data"]["allocations"][0]["total_payout_inr"] == 50000.0

    res_id = client.post(
        f"/api/v1/fpo/organizations/{fpo_id}/resolutions",
        headers=headers,
        json={"title": "Approve Cold Storage Expansion"},
    ).get_json()["data"]["id"]

    vote_resp = client.post(f"/api/v1/fpo/resolutions/{res_id}/vote", headers=headers, json={"choice": "for"})
    assert vote_resp.status_code == 200
    assert vote_resp.get_json()["data"]["votes_for"] == 1
