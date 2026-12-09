"""Integration tests for Farm Workforce Muster & Payroll disbursement."""


def test_workforce_attendance_and_payroll_finance_posting(client, make_user, auth_headers):
    farmer = make_user("wf_user@agrimind.test", role_name="farmer", full_name="Farm Manager")
    headers = auth_headers(farmer["email"], farmer["password"])["headers"]

    farm_id = client.post(
        "/api/v1/farms",
        headers=headers,
        json={"name": "Labor Ops Farm", "district": "Guntur", "state": "AP", "total_area_acres": 30},
    ).get_json()["data"]["id"]

    w = client.post(
        "/api/v1/workforce/workers",
        headers=headers,
        json={"farm_id": farm_id, "full_name": "Ramesh Kumar", "daily_wage_inr": 480, "piece_rate_per_kg_inr": 2.0},
    )
    assert w.status_code == 201
    worker_id = w.get_json()["data"]["id"]

    att = client.post(
        "/api/v1/workforce/attendance",
        headers=headers,
        json={"worker_id": worker_id, "work_date": "2026-12-08", "hours_worked": 8, "harvest_kg": 40},
    )
    assert att.status_code == 201
    assert att.get_json()["data"]["earned_wage_inr"] == 560.0

    pay = client.post(
        "/api/v1/workforce/payrolls",
        headers=headers,
        json={"farm_id": farm_id, "period_start": "2026-12-01", "period_end": "2026-12-10"},
    )
    assert pay.status_code == 201
    assert pay.get_json()["data"]["total_gross_inr"] == 560.0
