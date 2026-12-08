"""Integration tests for Phase 7C PR #76: Mandi Price Volatility & Hedging Signals."""


def test_mandi_volatility_spread_and_hedge_signal(client, make_user, auth_headers):
    make_user("mandi7c.seller@farm.test", role_name="farmer")
    hdr = auth_headers("mandi7c.seller@farm.test")["headers"]

    # Seed falling modal price benchmarks to trigger lock_forward_contract hedging signal
    for dt, modal in [("2026-12-01", 5600), ("2026-12-04", 5100), ("2026-12-08", 4500)]:
        res = client.post(
            "/api/v1/marketplace/mandi-benchmarks",
            headers=hdr,
            json={
                "market_name": "Latur APMC",
                "district": "Latur",
                "state": "Maharashtra",
                "crop_name": "Soybean",
                "price_date": dt,
                "min_price_quintal": modal - 200,
                "modal_price_quintal": modal,
                "max_price_quintal": modal + 200,
            },
        )
        assert res.status_code == 201

    vol = client.get("/api/v1/marketplace/mandi/volatility?crop_name=Soybean", headers=hdr)
    assert vol.status_code == 200
    d = vol.get_json()["data"]
    assert d["sample_count"] == 3
    assert d["trend_direction"] == "falling"
    assert d["cv_volatility_pct"] >= 6.0
    assert d["hedging_signal"] == "lock_forward_contract"
