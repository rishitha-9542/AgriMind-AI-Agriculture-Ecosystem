"""Phase 5 PR 27 End-to-End Workflow Integration Test spanning all 13 AgriMind platform domains."""

from datetime import date, timedelta
import io
from pathlib import Path

import cv2
import numpy as np


PROJECT_ROOT = Path(__file__).resolve().parents[3]
REAL_MODELS_DIR = PROJECT_ROOT / "ml" / "models"


def test_full_13_module_ecosystem_workflow(app, client, make_user, auth_headers):
    # ------------------------------------------------------------------
    # 1. Registration, RBAC Roles, Profile Update, Farm & Plot Setup
    # ------------------------------------------------------------------
    make_user("e2e.admin@example.com", role_name="admin", full_name="Platform Admin")
    make_user("e2e.agro@example.com", role_name="agronomist", full_name="Lead Agronomist")
    officer = make_user("e2e.officer@example.com", role_name="field_officer", full_name="Field Officer")
    make_user("e2e.buyer@example.com", role_name="farmer", full_name="Produce Buyer")

    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "E2E Farmer",
            "email": "e2e.farmer@example.com",
            "password": "StrongPassword!99",
            "role": "farmer",
            "district": "Pune",
            "state": "Maharashtra",
        },
    )
    assert reg.status_code == 201
    farmer_token = reg.get_json()["data"]["access_token"]
    farmer_hdr = {"Authorization": f"Bearer {farmer_token}"}

    admin_hdr = auth_headers("e2e.admin@example.com")["headers"]
    agro_hdr = auth_headers("e2e.agro@example.com")["headers"]
    officer_hdr = auth_headers("e2e.officer@example.com")["headers"]
    buyer_hdr = auth_headers("e2e.buyer@example.com")["headers"]

    prof = client.put(
        "/api/v1/profile", headers=farmer_hdr, json={"preferred_language": "en", "address_line1": "Plot 12, Baramati"}
    )
    assert prof.status_code == 200

    farm_res = client.post(
        "/api/v1/farms",
        headers=farmer_hdr,
        json={
            "name": "Sahyadri Integrated E2E Farm",
            "district": "Pune",
            "state": "Maharashtra",
            "total_area_acres": 10.0,
            "primary_water_source": "drip_tank",
            "ownership_type": "owned",
        },
    )
    assert farm_res.status_code == 201
    farm_id = farm_res.get_json()["data"]["id"]

    assign = client.put(
        f"/api/v1/farms/{farm_id}",
        headers=admin_hdr,
        json={"assigned_officer_id": officer["id"]},
    )
    assert assign.status_code == 200

    plot_res = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        headers=farmer_hdr,
        json={
            "name": "Block A Wheat",
            "plot_code": "E2E-A1",
            "area_acres": 4.0,
            "soil_type": "Black Cotton",
            "irrigation_type": "Drip",
            "current_crop": "Wheat",
            "status": "active",
        },
    )
    assert plot_res.status_code == 201
    plot_id = plot_res.get_json()["data"]["id"]

    # ------------------------------------------------------------------
    # 2. Local AI Crop Recommendation & Leaf Disease Detection
    # ------------------------------------------------------------------
    has_real_crop = (REAL_MODELS_DIR / "crop_recommendation" / "v1.0.0" / "model.joblib").is_file()
    has_real_disease = (REAL_MODELS_DIR / "disease_detection" / "v1.0.0" / "model.keras").is_file()
    if has_real_crop and has_real_disease:
        app.config["ML_MODELS_DIR"] = str(REAL_MODELS_DIR)
        assert client.post("/api/v1/ai/models/sync", headers=admin_hdr).status_code == 200

        crop_ai = client.post(
            "/api/v1/ai/crop-recommend",
            headers=farmer_hdr,
            json={
                "farm_id": farm_id,
                "plot_id": plot_id,
                "nitrogen": 90,
                "phosphorus": 42,
                "potassium": 43,
                "ph": 6.5,
                "temperature_c": 21.0,
                "humidity_pct": 82.0,
                "rainfall_mm": 210.0,
            },
        )
        assert crop_ai.status_code == 201

        img = np.full((128, 128, 3), (38, 160, 42), dtype=np.uint8)
        ok, enc = cv2.imencode(".png", img)
        assert ok
        dis_ai = client.post(
            "/api/v1/ai/disease-detect",
            headers=farmer_hdr,
            data={"image": (io.BytesIO(enc.tobytes()), "leaf.png"), "farm_id": str(farm_id), "plot_id": str(plot_id)},
            content_type="multipart/form-data",
        )
        assert dis_ai.status_code == 201
        detection_id = dis_ai.get_json()["data"]["id"]
    else:
        detection_id = None

    # ------------------------------------------------------------------
    # 3. Soil Testing, Lab Report Upload & Agronomist Verification
    # ------------------------------------------------------------------
    today_iso = date.today().isoformat()
    soil_res = client.post(
        "/api/v1/soil/tests",
        headers=farmer_hdr,
        json={
            "plot_id": plot_id,
            "sample_date": today_iso,
            "nitrogen_kg_ha": 240,
            "phosphorus_kg_ha": 35,
            "potassium_kg_ha": 210,
            "ph": 6.8,
            "organic_carbon_pct": 0.72,
            "soil_texture": "Black Cotton",
        },
    )
    assert soil_res.status_code == 201
    soil_test_id = soil_res.get_json()["data"]["id"]

    lab_res = client.post(
        "/api/v1/soil/lab-reports",
        headers=farmer_hdr,
        data={
            "plot_id": str(plot_id),
            "soil_test_id": str(soil_test_id),
            "lab_name": "AgriLab Pune",
            "report_date": today_iso,
            "attachment": (io.BytesIO(b"parameter,value\npH,6.8\n"), "report.csv"),
        },
        content_type="multipart/form-data",
    )
    assert lab_res.status_code == 201
    report_id = lab_res.get_json()["data"]["id"]
    assert client.post(f"/api/v1/soil/lab-reports/{report_id}/verify", headers=agro_hdr, json={"status": "verified"}).status_code == 200
    assert client.get(f"/api/v1/soil/plots/{plot_id}/analysis", headers=farmer_hdr).status_code == 200

    # ------------------------------------------------------------------
    # 4. Irrigation Scheduling, Water Logs, Budgets & Crop Water Engine
    # ------------------------------------------------------------------
    sched = client.post(
        "/api/v1/irrigation/schedules",
        headers=farmer_hdr,
        json={
            "plot_id": plot_id,
            "title": "Rabi Wheat Drip",
            "crop_name": "Wheat",
            "irrigation_method": "Drip",
            "start_date": today_iso,
            "planned_liters": 5000,
        },
    )
    assert sched.status_code == 201
    sched_id = sched.get_json()["data"]["id"]

    assert (
        client.post(
            "/api/v1/irrigation/budgets",
            headers=farmer_hdr,
            json={
                "farm_id": farm_id,
                "water_source": "borewell",
                "period_type": "monthly",
                "period_start": today_iso,
                "period_end": (date.today() + timedelta(days=30)).isoformat(),
                "allocated_liters": 25000,
            },
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/v1/irrigation/logs",
            headers=farmer_hdr,
            json={
                "plot_id": plot_id,
                "schedule_id": sched_id,
                "irrigated_date": today_iso,
                "water_source": "borewell",
                "volume_liters": 4200,
                "moisture_before_pct": 24,
                "moisture_after_pct": 38,
            },
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/v1/irrigation/water-requirement",
            headers=farmer_hdr,
            json={"plot_id": plot_id, "crop_name": "Wheat", "growth_stage": "mid_season"},
        ).status_code
        == 200
    )

    # ------------------------------------------------------------------
    # 5. Seed & Fertilizer Inventory, Suppliers & Purchase Orders
    # ------------------------------------------------------------------
    seed = client.post(
        "/api/v1/inventory/seeds",
        headers=farmer_hdr,
        json={
            "farm_id": farm_id,
            "crop_name": "Wheat",
            "variety_name": "HD-2967",
            "batch_number": "SEED-2601",
            "quantity_on_hand": 100,
            "reorder_level": 20,
            "unit_cost": 45,
        },
    )
    assert seed.status_code == 201
    seed_id = seed.get_json()["data"]["id"]

    sup = client.post(
        "/api/v1/inventory/suppliers",
        headers=farmer_hdr,
        json={"farm_id": farm_id, "name": "Sahyadri Agri Inputs", "supply_categories": "seeds,fertilizers"},
    )
    assert sup.status_code == 201
    sup_id = sup.get_json()["data"]["id"]

    po = client.post(
        "/api/v1/inventory/purchase-orders",
        headers=farmer_hdr,
        json={
            "farm_id": farm_id,
            "supplier_id": sup_id,
            "order_date": today_iso,
            "items": [{"item_type": "seed", "seed_item_id": seed_id, "item_name": "HD-2967 Seed", "quantity": 50, "unit_price": 45}],
        },
    )
    assert po.status_code == 201
    po_id = po.get_json()["data"]["id"]
    assert client.post(f"/api/v1/inventory/purchase-orders/{po_id}/submit", headers=farmer_hdr).status_code == 200
    assert client.post(f"/api/v1/inventory/purchase-orders/{po_id}/receive", headers=farmer_hdr).status_code == 200

    # ------------------------------------------------------------------
    # 6. Equipment Rental Catalog, Overlap Conflict & Return Settlement
    # ------------------------------------------------------------------
    asset = client.post(
        "/api/v1/equipment/assets",
        headers=officer_hdr,
        json={"name": "John Deere 5310", "category": "tractor", "hourly_rate": 600, "daily_rate": 3200, "security_deposit": 1500},
    )
    assert asset.status_code == 201
    asset_id = asset.get_json()["data"]["id"]

    b1_start = (date.today() + timedelta(days=2)).isoformat()
    b1_end = (date.today() + timedelta(days=4)).isoformat()
    bk = client.post(
        "/api/v1/equipment/bookings",
        headers=farmer_hdr,
        json={"equipment_id": asset_id, "farm_id": farm_id, "rate_type": "daily", "start_date": b1_start, "end_date": b1_end},
    )
    assert bk.status_code == 201
    bk_id = bk.get_json()["data"]["id"]
    assert client.post(f"/api/v1/equipment/bookings/{bk_id}/approve", headers=officer_hdr).status_code == 200
    # Overlapping booking rejected with 409
    assert (
        client.post(
            "/api/v1/equipment/bookings",
            headers=buyer_hdr,
            json={"equipment_id": asset_id, "rate_type": "daily", "start_date": b1_start, "end_date": b1_end},
        ).status_code
        == 409
    )
    assert client.post(f"/api/v1/equipment/bookings/{bk_id}/dispatch", headers=officer_hdr, json={}).status_code == 200
    assert (
        client.post(
            f"/api/v1/equipment/bookings/{bk_id}/return",
            headers=officer_hdr,
            json={"return_date": b1_end, "end_meter_reading": 18, "deposit_collected": 1500, "amount_paid": 9600},
        ).status_code
        == 200
    )

    # ------------------------------------------------------------------
    # 7. Agricultural Marketplace Listing, Checkout, Payment & Payout
    # ------------------------------------------------------------------
    lst = client.post(
        "/api/v1/marketplace/listings",
        headers=farmer_hdr,
        json={
            "farm_id": farm_id,
            "plot_id": plot_id,
            "title": "Organic Lokwan Wheat 500kg",
            "crop_name": "Wheat",
            "category": "grains",
            "available_quantity": 500,
            "price_per_unit": 40,
        },
    )
    assert lst.status_code == 201
    lst_id = lst.get_json()["data"]["id"]

    ord_res = client.post(
        "/api/v1/marketplace/orders",
        headers=buyer_hdr,
        json={"items": [{"listing_id": lst_id, "quantity": 100}], "delivery_fee": 200},
    )
    assert ord_res.status_code == 201
    ord_id = ord_res.get_json()["data"]["id"]
    pay_res = client.post(f"/api/v1/marketplace/orders/{ord_id}/pay", headers=buyer_hdr, json={"payment_method": "upi"})
    assert pay_res.status_code == 201
    pay_id = pay_res.get_json()["data"]["id"]
    assert client.post(f"/api/v1/marketplace/payments/{pay_id}/settle", headers=farmer_hdr, json={}).status_code == 200

    # ------------------------------------------------------------------
    # 8. Farm Finance Ledger & Profitability
    # ------------------------------------------------------------------
    assert (
        client.post(
            "/api/v1/finance/transactions",
            headers=farmer_hdr,
            json={
                "farm_id": farm_id,
                "entry_type": "income",
                "category": "harvest_sale",
                "crop_name": "Wheat",
                "season": "Rabi 2026",
                "transaction_date": today_iso,
                "amount": 40000,
            },
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/v1/finance/transactions",
            headers=farmer_hdr,
            json={
                "farm_id": farm_id,
                "entry_type": "expense",
                "category": "seeds",
                "crop_name": "Wheat",
                "season": "Rabi 2026",
                "transaction_date": today_iso,
                "amount": 10000,
            },
        ).status_code
        == 201
    )
    assert client.get("/api/v1/finance/profitability", headers=farmer_hdr).status_code == 200

    # ------------------------------------------------------------------
    # 9. Government Schemes Eligibility & Disbursement
    # ------------------------------------------------------------------
    seed_sch = client.post("/api/v1/schemes/seed-defaults", headers=admin_hdr)
    assert seed_sch.status_code == 201
    scheme_id = seed_sch.get_json()["data"]["items"][0]["id"]
    assert client.get(f"/api/v1/schemes/{scheme_id}/eligibility?farm_id={farm_id}", headers=farmer_hdr).status_code == 200
    app_res = client.post(
        "/api/v1/schemes/applications",
        headers=farmer_hdr,
        json={"scheme_id": scheme_id, "farm_id": farm_id, "requested_benefit_amount": 6000},
    )
    assert app_res.status_code == 201
    app_id = app_res.get_json()["data"]["id"]
    assert (
        client.post(
            f"/api/v1/schemes/applications/{app_id}/review",
            headers=admin_hdr,
            json={"status": "disbursed", "approved_amount": 6000},
        ).status_code
        == 200
    )

    # ------------------------------------------------------------------
    # 10. Expert Consultation & Resolution
    # ------------------------------------------------------------------
    experts = client.get("/api/v1/consultations/experts", headers=farmer_hdr).get_json()["data"]["items"]
    expert_id = experts[0]["id"]
    assert (
        client.post(
            "/api/v1/consultations/slots",
            headers=agro_hdr,
            json={"day_of_week": 1, "start_time": "09:00", "end_time": "12:00"},
        ).status_code
        == 201
    )
    cons = client.post(
        "/api/v1/consultations",
        headers=farmer_hdr,
        json={
            "expert_id": expert_id,
            "farm_id": farm_id,
            "plot_id": plot_id,
            "linked_soil_test_id": soil_test_id,
            "linked_disease_detection_id": detection_id,
            "topic": "soil_nutrition",
            "subject": "Wheat basal dose timing",
            "description": "Confirm NPK split doses after soil test.",
            "preferred_date": b1_start,
        },
    )
    assert cons.status_code == 201
    cons_id = cons.get_json()["data"]["id"]
    assert (
        client.post(
            f"/api/v1/consultations/{cons_id}/resolve",
            headers=agro_hdr,
            json={"diagnosis_summary": "Balanced basal NPK", "prescription_notes": "Apply urea split at crown root initiation."},
        ).status_code
        == 200
    )

    # ------------------------------------------------------------------
    # 11. Farmer Community Discussion & Accepted Answer
    # ------------------------------------------------------------------
    post_res = client.post(
        "/api/v1/community/posts",
        headers=farmer_hdr,
        json={"category": "crop_care", "title": "Best CRI irrigation timing?", "body": "21 DAS optimal for wheat?"},
    )
    assert post_res.status_code == 201
    pid = post_res.get_json()["data"]["id"]
    assert client.post(f"/api/v1/community/posts/{pid}/upvote", headers=buyer_hdr).status_code == 200
    rep = client.post(
        f"/api/v1/community/posts/{pid}/replies",
        headers=agro_hdr,
        json={"body": "Yes, 20-25 DAS Crown Root Initiation is critical."},
    )
    assert rep.status_code == 201
    rid = rep.get_json()["data"]["id"]
    assert client.post(f"/api/v1/community/posts/{pid}/replies/{rid}/accept", headers=farmer_hdr).status_code == 200

    # ------------------------------------------------------------------
    # 12. Agricultural Logistics & Delivery Tracking
    # ------------------------------------------------------------------
    veh = client.post(
        "/api/v1/logistics/vehicles",
        headers=officer_hdr,
        json={
            "registration_number": "MH-12-AG-9001",
            "vehicle_type": "mini_truck",
            "capacity_kg": 2000,
            "driver_name": "Suresh P",
            "rate_per_km": 20,
        },
    )
    assert veh.status_code == 201
    vid = veh.get_json()["data"]["id"]

    shp = client.post(
        "/api/v1/logistics/shipments",
        headers=farmer_hdr,
        json={
            "vehicle_id": vid,
            "order_id": ord_id,
            "farm_id": farm_id,
            "origin_location": "Baramati Farm Gate",
            "destination_location": "Pune Market Yard",
            "cargo_description": "Lokwan Wheat 100kg",
            "cargo_weight_kg": 100,
            "distance_km": 95,
            "scheduled_pickup_at": f"{today_iso}T08:00:00",
            "expected_delivery_at": f"{today_iso}T18:00:00",
        },
    )
    assert shp.status_code == 201
    sid = shp.get_json()["data"]["id"]
    assert (
        client.post(
            f"/api/v1/logistics/shipments/{sid}/checkpoints",
            headers=officer_hdr,
            json={"location_name": "Pune Yard Bay 1", "checkpoint_status": "delivered", "recorded_at": f"{today_iso}T15:00:00"},
        ).status_code
        == 201
    )

    # ------------------------------------------------------------------
    # 13. Cross-Module Advanced Analytics & Integrated Dashboard Summary
    # ------------------------------------------------------------------
    ov = client.get("/api/v1/analytics/overview", headers=farmer_hdr)
    assert ov.status_code == 200
    data = ov.get_json()["data"]
    assert data["farms"]["total_farms"] == 1
    assert data["soil_and_irrigation"]["soil_tests_count"] == 1
    assert data["soil_and_irrigation"]["total_water_liters"] == 4200.0
    assert data["finance"]["net_profit"] == 30000.0
    assert data["marketplace"]["orders_count"] == 1
    assert data["schemes"]["disbursed_subsidies_amount"] == 6000.0
    assert data["community_and_advisory"]["consultations_resolved"] == 1
    assert data["community_and_advisory"]["community_resolved_posts"] == 1
    assert data["logistics"]["delivered_shipments"] == 1
    assert data["logistics"]["on_time_rate_pct"] == 100.0

    dash = client.get("/api/v1/dashboard/summary", headers=farmer_hdr).get_json()["data"]
    assert dash["phase4_kpis"]["finance_net_profit"] == 30000.0
    assert dash["phase4_kpis"]["subsidies_disbursed"] == 6000.0
    assert dash["phase4_kpis"]["shipments_total"] == 1
