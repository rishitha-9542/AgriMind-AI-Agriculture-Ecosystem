"""Phase 4 PR 18 integration tests: Crop-wise profitability, ROI, per-acre metrics, and CSV export."""


def test_crop_profitability_roi_cashflow_and_csv_export(client, make_user, auth_headers):
    make_user("prof.farmer@example.com", role_name="farmer", full_name="Profit Farmer")
    make_user("prof.other@example.com", role_name="farmer", full_name="Other Farmer")

    hdr = auth_headers("prof.farmer@example.com")["headers"]
    other_hdr = auth_headers("prof.other@example.com")["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=hdr,
        json={"name": "Golden Harvest Farm", "total_area_acres": 10.0, "district": "Ludhiana", "state": "Punjab"},
    ).get_json()["data"]["id"]

    entries = [
        {"entry_type": "expense", "category": "seeds", "crop_name": "Wheat", "season": "Rabi-2026", "transaction_date": "2026-11-01", "amount": 10000},
        {"entry_type": "expense", "category": "fertilizer", "crop_name": "Wheat", "season": "Rabi-2026", "transaction_date": "2026-11-20", "amount": 10000},
        {"entry_type": "income", "category": "harvest_sale", "crop_name": "Wheat", "season": "Rabi-2026", "transaction_date": "2026-12-05", "amount": 50000},
        {"entry_type": "expense", "category": "labor", "crop_name": "Rice", "season": "Kharif-2026", "transaction_date": "2026-10-10", "amount": 15000},
        {"entry_type": "income", "category": "harvest_sale", "crop_name": "Rice", "season": "Kharif-2026", "transaction_date": "2026-12-06", "amount": 25000},
    ]
    for e in entries:
        assert client.post("/api/v1/finance/transactions", headers=hdr, json={"farm_id": farm_id, **e}).status_code == 201

    rep = client.get("/api/v1/finance/profitability", headers=hdr).get_json()["data"]
    summary = rep["summary"]
    assert summary["total_income"] == 75000.0
    assert summary["total_expense"] == 35000.0
    assert summary["net_profit"] == 40000.0
    assert summary["profit_per_acre"] == 4000.0

    # Wheat profit = 30,000 on 20,000 cost -> 150% ROI; Rice profit = 10,000
    assert rep["by_crop"][0]["crop_name"] == "Wheat"
    assert rep["by_crop"][0]["net_profit"] == 30000.0
    assert rep["by_crop"][0]["roi_pct"] == 150.0
    assert rep["by_crop"][1]["crop_name"] == "Rice"
    assert len(rep["monthly_cashflow"]) == 3

    # CSV export includes headers and ledger rows
    csv_res = client.get("/api/v1/finance/export.csv", headers=hdr)
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.content_type
    text = csv_res.data.decode("utf-8")
    assert "ledger_code,transaction_date,entry_type" in text
    assert "Wheat" in text

    # Other farmer isolated -> 0 income/expense
    other_rep = client.get("/api/v1/finance/profitability", headers=other_hdr).get_json()["data"]
    assert other_rep["summary"]["total_income"] == 0.0
