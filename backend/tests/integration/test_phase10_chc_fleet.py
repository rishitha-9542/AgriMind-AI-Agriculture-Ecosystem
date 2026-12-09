"""Integration tests for CHC Service Centers & Drone-as-a-Service Dispatches."""


def test_chc_center_dispatch_and_finance_settlement(client, make_user, auth_headers):
    farmer = make_user("chc_user@agrimind.test", role_name="farmer", full_name="CHC Operator")
    headers = auth_headers(farmer["email"], farmer["password"])["headers"]
    farm_id = client.post(
        "/api/v1/farms",
        headers=headers,
        json={"name": "SMAM Hub Farm", "district": "Karnal", "state": "Haryana", "total_area_acres": 20},
    ).get_json()["data"]["id"]

    c = client.post("/api/v1/chc/centers", headers=headers, json={"farm_id": farm_id, "center_name": "Karnal CHC"})
    assert c.status_code == 201
    cid = c.get_json()["data"]["id"]

    d = client.post(
        "/api/v1/chc/dispatches",
        headers=headers,
        json={"center_id": cid, "service_type": "drone_spray", "operator_name": "Vikram", "acres_serviced": 12},
    )
    assert d.status_code == 201
    assert d.get_json()["data"]["total_fee_inr"] == 5400.0

    comp = client.post(f"/api/v1/chc/dispatches/{d.get_json()['data']['id']}/complete", headers=headers)
    assert comp.status_code == 200
    assert comp.get_json()["data"]["status"] == "completed"
