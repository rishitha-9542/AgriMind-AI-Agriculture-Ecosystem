"""Agronomic seasonal crop activity calendar, growth-stage GDD targets & harvest readiness engine."""

from __future__ import annotations

from datetime import date, timedelta

CROP_CYCLE_BLUEPRINTS: dict[str, dict] = {
    "wheat": {
        "cycle_days": 125,
        "target_gdd": 1450.0,
        "yield_kg_per_acre": 1850.0,
        "ideal_harvest_moisture_pct": 14.0,
        "milestones": [
            (0, "Basal Land Prep & Sowing", "sowing", "emergence", "DAP 50 kg/ac + Certified seed 45 kg/ac", 6.0, "high"),
            (21, "CRI Stage Irrigation & Urea Top-Dress", "irrigation", "crown_root_init", "Urea 35 kg/ac", 4.0, "urgent"),
            (45, "Active Tillering Weed & Scouting Check", "scouting", "tillering", "Broadleaf herbicide review", 2.5, "normal"),
            (70, "Booting / Flowering Rust Surveillance", "spraying", "booting", "Preventive propiconazole if needed", 3.5, "high"),
            (105, "Dough Stage Irrigation Cutoff", "irrigation", "milk_dough", "Stop irrigation 18 days pre-harvest", 1.5, "normal"),
            (125, "Combine / Manual Harvest & Bagging", "harvest", "physiological_maturity", "Clean combine & moisture tester", 10.0, "urgent"),
        ],
    },
    "rice": {
        "cycle_days": 130,
        "target_gdd": 1850.0,
        "yield_kg_per_acre": 2100.0,
        "ideal_harvest_moisture_pct": 20.0,
        "milestones": [
            (0, "Puddling & Transplanting", "sowing", "transplanting", "21-day seedlings + Basal NPK", 8.0, "high"),
            (20, "First Weeding & Top Dressing", "weeding", "active_tillering", "Urea 30 kg/ac + ZnSO4", 6.0, "normal"),
            (45, "Panicle Initiation Fertilizer Split", "fertilization", "panicle_initiation", "MOP 20 kg/ac + Urea 25 kg/ac", 3.0, "high"),
            (75, "Booting Blast & Stem Borer Check", "scouting", "heading", "Pheromone trap count", 2.5, "high"),
            (112, "Drain Standing Water Pre-Harvest", "irrigation", "ripening", "Drain field 15 days before cut", 2.0, "normal"),
            (130, "Paddy Harvest & Moisture Drying", "harvest", "maturity", "Dry to 14% for storage lot", 11.0, "urgent"),
        ],
    },
    "soybean": {
        "cycle_days": 100,
        "target_gdd": 1350.0,
        "yield_kg_per_acre": 950.0,
        "ideal_harvest_moisture_pct": 13.0,
        "milestones": [
            (0, "Rhizobium Inoculated Ridge Sowing", "sowing", "emergence", "Rhizobium + PSB culture", 5.0, "high"),
            (25, "Inter-cultivation Weed Control", "weeding", "vegetative_v3", "Hoeing / selective herbicide", 4.5, "normal"),
            (45, "Flowering Pod-Set Borax Spray", "fertilization", "bloom_r1", "19:19:19 foliar + Boron", 3.0, "normal"),
            (65, "Defoliator & Rust Scouting", "scouting", "pod_fill_r5", "Sticky traps & sweep net", 2.5, "high"),
            (100, "Pod Shatter Check & Harvest", "harvest", "maturity_r8", "Harvest before midday heat", 8.0, "urgent"),
        ],
    },
    "tomato": {
        "cycle_days": 95,
        "target_gdd": 1200.0,
        "yield_kg_per_acre": 9500.0,
        "ideal_harvest_moisture_pct": 55.0,
        "milestones": [
            (0, "Drip Mulch Laying & Transplanting", "sowing", "establishment", "Neem cake + Trichoderma drench", 7.0, "high"),
            (20, "Staking, Pruning & Calcium Nitrate", "fertilization", "vegetative", "13:0:45 + CaNO3 drip fertigation", 6.0, "normal"),
            (40, "Early Blight & Whitefly Spray Gate", "spraying", "flowering", "Imidacloprid / copper oxychloride", 3.5, "high"),
            (60, "Fruit Sizing Drip Moisture Check", "irrigation", "fruit_fill", "Target 60-68% root moisture", 2.0, "normal"),
            (85, "First Breaker-Stage Crate Picking", "harvest", "breaker_picking", "Ventilated 20kg plastic crates", 9.0, "urgent"),
        ],
    },
}

DEFAULT_BLUEPRINT: dict = {
    "cycle_days": 115,
    "target_gdd": 1400.0,
    "yield_kg_per_acre": 1400.0,
    "ideal_harvest_moisture_pct": 16.0,
    "milestones": [
        (0, "Seedbed Preparation & Sowing", "sowing", "emergence", "Soil test aligned basal NPK", 5.5, "high"),
        (25, "Early Weed Management & Gap Filling", "weeding", "vegetative", "Manual / mechanical weeding", 4.0, "normal"),
        (50, "Mid-Cycle Top Dressing & Irrigation", "fertilization", "reproductive", "Nitrogen split + drip check", 3.5, "high"),
        (75, "Pest & Disease Surveillance Walk", "scouting", "grain_fruit_fill", "Pest threshold walk", 2.5, "high"),
        (115, "Crop Harvest & Storage Grading", "harvest", "maturity", "Grade A/B sorting & weighing", 9.0, "urgent"),
    ],
}


def generate_season_milestones(crop_name: str, sowing_date: date, area_acres: float) -> list[dict]:
    """Generate dated agronomic field tasks calibrated to crop phenology and acreage."""
    bp = CROP_CYCLE_BLUEPRINTS.get((crop_name or "").strip().lower(), DEFAULT_BLUEPRINT)
    area_factor = max(0.5, min(5.0, float(area_acres) / 2.0))
    tasks = []
    for day_offset, title, task_type, stage, inputs, base_hrs, priority in bp["milestones"]:
        est_hours = round(base_hrs * area_factor, 2)
        crew = 2 if est_hours <= 6 else 4
        est_cost = round(est_hours * 140.0, 2)
        tasks.append(
            {
                "title": title,
                "task_type": task_type,
                "growth_stage": stage,
                "due_date": (sowing_date + timedelta(days=day_offset)).isoformat(),
                "estimated_labor_hours": est_hours,
                "crew_size": crew,
                "estimated_cost_inr": est_cost,
                "priority": priority,
                "checklist": [
                    f"Crop stage: {stage}",
                    f"Recommended inputs: {inputs}",
                    f"Target acreage: {float(area_acres):.2f} ac",
                ],
            }
        )
    return tasks


def evaluate_harvest_readiness(
    crop_name: str,
    *,
    area_acres: float,
    sowing_date: date,
    evaluation_date: date,
    accumulated_gdd: float | None = None,
    soil_moisture_pct: float | None = None,
    forecast_rain_mm: float = 0.0,
    active_disease_alerts: int = 0,
    stored_warehouse_kg: float = 0.0,
) -> dict:
    """Compute harvest maturity score, recommended harvest date, and weather/storage risk."""
    bp = CROP_CYCLE_BLUEPRINTS.get((crop_name or "").strip().lower(), DEFAULT_BLUEPRINT)
    days_elapsed = max(0, (evaluation_date - sowing_date).days)
    cycle_days = bp["cycle_days"]
    target_gdd = bp["target_gdd"]

    day_ratio = min(1.15, days_elapsed / max(1, cycle_days))
    gdd_val = float(accumulated_gdd) if accumulated_gdd is not None else round(days_elapsed * 12.2, 1)
    gdd_ratio = min(1.15, gdd_val / max(1.0, target_gdd))
    maturity_progress = (day_ratio * 0.5 + gdd_ratio * 0.5) * 100.0

    rain_penalty = 20.0 if forecast_rain_mm >= 20.0 else (8.0 if forecast_rain_mm >= 8.0 else 0.0)
    disease_penalty = min(20.0, active_disease_alerts * 10.0)
    score = round(max(0.0, min(100.0, maturity_progress - rain_penalty - disease_penalty)), 1)

    est_yield_kg = round(float(area_acres) * bp["yield_kg_per_acre"] * (0.95 if active_disease_alerts else 1.0), 1)
    warehouse_capacity_ok = stored_warehouse_kg >= 0

    if active_disease_alerts > 0 and maturity_progress >= 82.0:
        status = "urgent_disease_rescue"
        action = "Expedite dry harvest immediately to curb late-stage disease spoilage."
    elif maturity_progress >= 92.0 and forecast_rain_mm >= 20.0:
        status = "hold_rain_warning"
        action = f"Crop mature ({maturity_progress:.0f}%), but hold 48h or arrange tarpaulin cover due to {forecast_rain_mm:.0f}mm rain."
    elif maturity_progress >= 92.0 and (soil_moisture_pct is None or soil_moisture_pct <= 45.0 or (crop_name or "").lower() == "tomato"):
        status = "optimal_window"
        action = "Crop reached physiological maturity with safe dry harvest window. Dispatch harvest crew."
    elif maturity_progress >= 75.0:
        status = "approaching_maturity"
        action = "Prepare harvesting equipment, crates/gunny bags, and finalize forward contract slots."
    else:
        status = "immature"
        action = f"Continue crop management; expected harvest in ~{max(1, cycle_days - days_elapsed)} days."

    recommended_date = (sowing_date + timedelta(days=cycle_days)).isoformat()
    return {
        "days_since_sowing": days_elapsed,
        "cycle_days_target": cycle_days,
        "accumulated_gdd": round(gdd_val, 2),
        "target_gdd": target_gdd,
        "maturity_progress_pct": round(maturity_progress, 1),
        "readiness_score": score,
        "readiness_status": status,
        "estimated_yield_kg": est_yield_kg,
        "warehouse_capacity_ok": warehouse_capacity_ok,
        "recommended_harvest_date": recommended_date,
        "recommended_action": action,
    }
