"""Inspect configured database schema: tables, indexes, foreign keys, and seeded RBAC roles."""

import json
import os
from pathlib import Path
import sys

from dotenv import load_dotenv
from sqlalchemy import create_engine, inspect, text

BACKEND_DIR = Path(__file__).resolve().parents[1]
EXPECTED_CORE_TABLES = {
    "roles",
    "users",
    "user_profiles",
    "refresh_tokens",
    "password_reset_tokens",
    "audit_logs",
    "farms",
    "farm_plots",
    "plot_histories",
    "ml_models",
    "crop_recommendations",
    "disease_detections",
    "soil_tests",
    "soil_lab_reports",
    "irrigation_schedules",
    "water_consumption_logs",
    "water_budgets",
    "seed_inventory_items",
    "seed_transactions",
    "fertilizer_inventory_items",
    "fertilizer_transactions",
    "suppliers",
    "purchase_orders",
    "purchase_order_items",
    "equipment_assets",
    "equipment_maintenance_logs",
    "equipment_bookings",
    "equipment_settlements",
    "marketplace_listings",
    "marketplace_orders",
    "marketplace_order_items",
    "marketplace_payments",
    "finance_transactions",
    "farm_expense_budgets",
    "government_schemes",
    "scheme_applications",
    "expert_consultations",
    "consultation_messages",
    "expert_availability_slots",
    "community_posts",
    "community_replies",
    "community_reactions",
    "logistics_vehicles",
    "logistics_shipments",
    "shipment_checkpoints",
    "equipment_usage_logs",
    "marketplace_reviews",
    "marketplace_price_offers",
    "farm_loans",
    "farm_loan_repayments",
    "scheme_bookmarks",
    "scheme_document_checks",
    "consultation_followup_tasks",
    "logistics_cold_chain_alerts",
    # Phase 6 tables (migrations 20261208_0029 .. 20261208_0048)
    "iot_devices",
    "iot_sensor_readings",
    "iot_alert_rules",
    "iot_automation_triggers",
    "iot_automation_executions",
    "weather_observations",
    "weather_advisories",
    "climate_risk_assessments",
    "climate_contingency_plans",
    "crop_rotation_plans",
    "crop_rotation_seasons",
    "disease_outbreak_alerts",
    "preventive_spray_protocols",
    "plot_geo_zones",
    "variable_rate_prescriptions",
    "scouting_missions",
    "scouting_observations",
    "financial_forecasts",
    "forecast_scenarios",
    "crop_insurance_policies",
    "insurance_claims",
    "warehouse_storage_lots",
    "traceability_events",
    "forward_contracts",
    "cooperative_pool_offers",
    "mandi_price_benchmarks",
    "notifications",
    "notification_preferences",
    "automation_rules",
    "automation_execution_logs",
    "report_definitions",
    "generated_report_runs",
    "organization_quotas",
    "data_quality_check_runs",
    "sla_breach_incidents",
    "mobile_field_sync_batches",
    "field_quick_captures",
    "carbon_practice_logs",
    "carbon_credit_batches",
    "field_tasks",
    "harvest_readiness_checks",
    "grain_quality_assays",
    "processing_batch_runs",
    # Phase 7A AI & Agronomy Intelligence tables (migrations 20261208_0049 .. 20261208_0053)
    "ml_model_health_snapshots",
    "crop_yield_forecasts",
    "ai_recommendation_feedbacks",
    "agronomic_anomaly_flags",
    "model_drift_reports",
    # Phase 7B IoT & Smart Farming tables (migrations 20261208_0054 .. 20261208_0060)
    "iot_device_calibration_logs",
    "iot_rule_alert_events",
    "pump_energy_telemetry",
    "microclimate_threshold_events",
    "precision_application_logs",
    "fertigation_recipe_runs",
    "iot_edge_gateway_syncs",
    # Phase 7C Finance, Marketplace & Enterprise tables (migrations 20261208_0061 .. 20261208_0066)
    "cooperative_pool_settlements",
    "marketplace_tax_invoices",
    "farm_credit_score_reports",
    "cashflow_hedge_plans",
    "tenant_usage_snapshots",
    "carbon_credit_transfers",
    # Phase 7D Security & Automation Resilience tables (migration 20261208_0067)
    "automation_webhook_deliveries",
    # Phase 8 Remote Sensing tables
    "satellite_pass_records",
    "plot_vegetation_indices",
    "drone_flight_plans",
    "livestock_herds",
    "milk_yield_logs",
    "veterinary_health_events",
    "feed_ration_plans",
    "fpo_organizations",
    "fpo_member_shares",
    "fpo_dividend_runs",
    "fpo_resolution_votes",
    "packhouse_facilities",
    "precooling_batches",
    "cold_chamber_telemetry",
    "packhouse_dispatch_manifests",
    "nutrient_blend_prescriptions",
    "pest_ipm_alerts",
    "seed_lot_certifications",
    "electronic_warehouse_receipts",
    "pledge_loan_drawdowns",
    "crop_input_credit_lines",
    "pre_harvest_interval_rules",
    "pesticide_mrl_tests",
    "phytosanitary_certificates",
    "export_lot_inspections",
    "solar_pump_arrays",
    "aquifer_drawdown_logs",
    "net_metering_feed_ins",
    "agronomic_trial_protocols",
    "trial_observation_metrics",
    "trial_statistical_summaries",
    "farm_worker_profiles",
    "workforce_attendance_logs",
    "workforce_payroll_runs",
    "apiary_colonies",
    "pollination_contracts",
    "honey_harvest_lots",
    "watershed_structures",
    "agroforestry_tree_stands",
    "farm_fixed_assets",
    "asset_depreciation_entries",
    "soil_microbiome_assays",
    "biofertilizer_inoculation_logs",
    "compost_batch_curings",
    "chc_service_centers",
    "chc_operator_dispatches",
    "polyhouse_bays",
    "hydroponic_nutrient_doses",
    "data_consent_records",
    "scoped_api_keys",
}


def inspect_database(database_url: str) -> dict:
    """Inspect schema objects, Alembic version, and core seeded roles."""
    engine = create_engine(database_url)
    try:
        inspector = inspect(engine)
        tables = set(inspector.get_table_names())
        missing_tables = sorted(EXPECTED_CORE_TABLES - tables)

        fk_count = sum(len(inspector.get_foreign_keys(t)) for t in tables)
        index_count = sum(len(inspector.get_indexes(t)) for t in tables)

        alembic_rev = None
        roles_seeded = []
        with engine.connect() as conn:
            if "alembic_version" in tables:
                row = conn.execute(text("SELECT version_num FROM alembic_version LIMIT 1")).fetchone()
                alembic_rev = row[0] if row else None
            if "roles" in tables:
                roles_seeded = [r[0] for r in conn.execute(text("SELECT name FROM roles ORDER BY name")).fetchall()]

        return {
            "dialect": engine.dialect.name,
            "table_count": len(tables),
            "missing_expected_tables": missing_tables,
            "foreign_key_count": fk_count,
            "index_count": index_count,
            "alembic_version": alembic_rev,
            "roles_seeded": roles_seeded,
            "schema_complete": len(missing_tables) == 0,
        }
    finally:
        engine.dispose()


def main() -> int:
    load_dotenv(BACKEND_DIR / ".env")
    database_url = os.getenv("DATABASE_URL", "")
    if not database_url:
        print("ERROR: DATABASE_URL is not configured in backend/.env or environment.", file=sys.stderr)
        return 1

    report = inspect_database(database_url)
    print(json.dumps(report, indent=2))
    return 0 if report["schema_complete"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
