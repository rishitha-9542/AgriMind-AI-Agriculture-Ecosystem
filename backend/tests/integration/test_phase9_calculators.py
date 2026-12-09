"""Integration tests for Engineering, Agronomy, Frost, Salinity & Actuarial Calculators."""


def test_all_engineering_calculators_endpoints(client, make_user, auth_headers):
    farmer = make_user("calc_user@agrimind.test", role_name="farmer", full_name="Calc Grower")
    headers = auth_headers(farmer["email"], farmer["password"])["headers"]

    assert client.post("/api/v1/calculators/penman-et0", headers=headers, json={"t_max_c": 34}).status_code == 200
    assert client.post("/api/v1/calculators/salinity-gypsum", headers=headers, json={"na_meq_l": 22}).status_code == 200
    assert client.post("/api/v1/calculators/pump-hydraulics", headers=headers, json={"total_flow_lps": 6}).status_code == 200
    assert client.post("/api/v1/calculators/frost-risk", headers=headers, json={"sunset_temp_c": 6}).status_code == 200
    assert client.post("/api/v1/calculators/greenhouse-vpd", headers=headers, json={"inside_temp_c": 32}).status_code == 200
    assert client.post("/api/v1/calculators/silage-fermentation", headers=headers, json={"dry_matter_pct": 33}).status_code == 200
    assert client.post("/api/v1/calculators/price-forecast", headers=headers, json={"prices": [2100, 2150, 2200, 2260]}).status_code == 200
    assert client.post("/api/v1/calculators/mandi-arbitrage", headers=headers, json={"local_price": 2000, "terminal_price": 2400}).status_code == 200
    assert client.post("/api/v1/calculators/actuarial-insurance", headers=headers, json={"historical_yields": [4100, 4200, 3100, 4400, 3900]}).status_code == 200
