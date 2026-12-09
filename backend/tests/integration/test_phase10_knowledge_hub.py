"""Integration tests for Knowledge Hub API endpoints."""


def test_knowledge_hub_endpoints(client, make_user, auth_headers):
    farmer = make_user("kh_user@agrimind.test", role_name="farmer", full_name="Knowledge Farmer")
    headers = auth_headers(farmer["email"], farmer["password"])["headers"]

    assert len(client.get("/api/v1/knowledge/crops?season=rabi", headers=headers).get_json()["data"]["items"]) >= 10
    assert client.post("/api/v1/knowledge/crops/suitability-matrix", headers=headers, json={"season": "rabi", "soil_ph": 7.0}).status_code == 200
    assert client.get("/api/v1/knowledge/ipm/tomato", headers=headers).status_code == 200
    assert client.post("/api/v1/knowledge/ipm/spray-plan", headers=headers, json={"crop_key": "rice", "target_key": "rice_blast"}).status_code == 200
    assert client.get("/api/v1/knowledge/commodities", headers=headers).status_code == 200
    assert client.post("/api/v1/knowledge/commodities/grade", headers=headers, json={"commodity_key": "wheat", "moisture_pct": 11, "foreign_matter_pct": 0.4, "damaged_pct": 0.5}).status_code == 200
    assert client.get("/api/v1/knowledge/agro-zones?state=Punjab", headers=headers).status_code == 200
    assert client.post("/api/v1/knowledge/equipment-tco", headers=headers, json={"model_code": "TRAC-50"}).status_code == 200
