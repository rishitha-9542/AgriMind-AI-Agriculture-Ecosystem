"""Integration tests for Agri-Fintech e-NWR Pledge Financing & LTV Margin Calls."""


def test_enwr_pledge_ltv_margin_call_and_release(client, make_user, auth_headers):
    farmer = make_user("fintech_user@agrimind.test", role_name="farmer", full_name="Fintech Farmer")
    headers = auth_headers(farmer["email"], farmer["password"])["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=headers,
        json={"name": "Vault Grain Farm", "district": "Karnal", "state": "Haryana", "total_area_acres": 20},
    ).get_json()["data"]["id"]

    enwr = client.post(
        "/api/v1/fintech/enwrs",
        headers=headers,
        json={"farm_id": farm_id, "commodity": "Basmati Paddy", "quantity_quintals": 100, "benchmark_price_inr_qtl": 3500, "warehouse_name": "Karnal WDRA Vault"},
    )
    assert enwr.status_code == 201
    enwr_id = enwr.get_json()["data"]["id"]

    # Over-cap LTV (>75%) must fail cleanly
    bad_loan = client.post(f"/api/v1/fintech/enwrs/{enwr_id}/pledge", headers=headers, json={"principal_inr": 300000})
    assert bad_loan.status_code == 400

    loan = client.post(f"/api/v1/fintech/enwrs/{enwr_id}/pledge", headers=headers, json={"principal_inr": 245000})
    assert loan.status_code == 201
    loan_id = loan.get_json()["data"]["id"]

    # Price drop triggers margin call (LTV >= 82%)
    mtm = client.post(f"/api/v1/fintech/pledge-loans/{loan_id}/mark-to-market", headers=headers, json={"benchmark_price_inr_qtl": 2800})
    assert mtm.status_code == 200
    assert mtm.get_json()["data"]["margin_call_triggered"] is True

    rep = client.post(f"/api/v1/fintech/pledge-loans/{loan_id}/repay", headers=headers, json={"amount_inr": 245000})
    assert rep.status_code == 200
    assert rep.get_json()["data"]["status"] == "settled"
