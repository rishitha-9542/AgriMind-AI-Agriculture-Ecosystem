"""Domain constants for roles, permissions, soils, irrigation, and plot statuses."""

ROLE_DEFINITIONS = {
    "admin": {
        "display_name": "Admin",
        "description": "Full administrative control over users, roles, audit logs, and farm records.",
        "permissions": [
            "users:read",
            "users:manage",
            "roles:read",
            "roles:manage",
            "audit:read",
            "farms:read_all",
            "farms:manage_all",
            "plots:read_all",
            "plots:manage_all",
            "profile:manage_own",
            "dashboard:admin",
            "ai:predict",
            "ai:history_read",
            "ai:models_manage",
            "soil:read",
            "soil:manage",
            "soil:verify",
            "irrigation:read",
            "irrigation:manage",
            "inventory:read",
            "inventory:manage",
            "equipment:read",
            "equipment:manage",
            "marketplace:read",
            "marketplace:sell",
            "marketplace:buy",
            "finance:read",
            "finance:manage",
            "schemes:read",
            "schemes:manage",
            "schemes:apply",
            "consultation:read",
            "consultation:request",
            "consultation:advise",
            "community:read",
            "community:post",
            "community:moderate",
            "logistics:read",
            "logistics:manage",
            "analytics:read",
            "iot:read",
            "iot:manage",
            "weather:read",
            "weather:manage",
            "precision:read",
            "precision:manage",
            "notifications:read",
            "notifications:manage",
            "reports:read",
            "reports:manage",
            "carbon:read",
            "carbon:manage",
            "operations:read",
            "operations:manage",
            "quality:read",
            "quality:manage",
        ],
    },
    "farmer": {
        "display_name": "Farmer",
        "description": "Manages owned farms, plots, crop cycles, and personal profile.",
        "permissions": [
            "farms:read_own",
            "farms:manage_own",
            "plots:read_own",
            "plots:manage_own",
            "profile:manage_own",
            "dashboard:farmer",
            "ai:predict",
            "ai:history_read",
            "soil:read",
            "soil:manage",
            "irrigation:read",
            "irrigation:manage",
            "inventory:read",
            "inventory:manage",
            "equipment:read",
            "equipment:manage",
            "marketplace:read",
            "marketplace:sell",
            "marketplace:buy",
            "finance:read",
            "finance:manage",
            "schemes:read",
            "schemes:apply",
            "consultation:read",
            "consultation:request",
            "community:read",
            "community:post",
            "logistics:read",
            "logistics:manage",
            "analytics:read",
            "iot:read",
            "iot:manage",
            "weather:read",
            "weather:manage",
            "precision:read",
            "precision:manage",
            "notifications:read",
            "notifications:manage",
            "carbon:read",
            "carbon:manage",
            "operations:read",
            "operations:manage",
            "quality:read",
            "quality:manage",
        ],
    },
    "agronomist": {
        "display_name": "Agronomist",
        "description": "Reviews farm and plot agronomy data and updates crop advisory fields.",
        "permissions": [
            "farms:read_all",
            "plots:read_all",
            "plots:update_crop",
            "profile:manage_own",
            "dashboard:agronomist",
            "ai:predict",
            "ai:history_read",
            "soil:read",
            "soil:manage",
            "soil:verify",
            "irrigation:read",
            "irrigation:manage",
            "inventory:read",
            "equipment:read",
            "marketplace:read",
            "finance:read",
            "schemes:read",
            "consultation:read",
            "consultation:advise",
            "community:read",
            "community:post",
            "logistics:read",
            "analytics:read",
            "iot:read",
            "weather:read",
            "weather:manage",
            "precision:read",
            "precision:manage",
            "notifications:read",
            "notifications:manage",
            "carbon:read",
            "carbon:manage",
            "operations:read",
            "operations:manage",
            "quality:read",
            "quality:manage",
        ],
    },
    "field_officer": {
        "display_name": "Field Officer",
        "description": "Inspects farms and manages plots for assigned field operations.",
        "permissions": [
            "farms:read_all",
            "farms:read_assigned",
            "farms:manage_assigned",
            "plots:read_assigned",
            "plots:manage_assigned",
            "profile:manage_own",
            "dashboard:field_officer",
            "ai:predict",
            "ai:history_read",
            "soil:read",
            "soil:manage",
            "irrigation:read",
            "irrigation:manage",
            "inventory:read",
            "inventory:manage",
            "equipment:read",
            "equipment:manage",
            "marketplace:read",
            "marketplace:buy",
            "finance:read",
            "finance:manage",
            "schemes:read",
            "schemes:apply",
            "consultation:read",
            "consultation:request",
            "community:read",
            "community:post",
            "logistics:read",
            "logistics:manage",
            "analytics:read",
            "iot:read",
            "iot:manage",
            "weather:read",
            "weather:manage",
            "precision:read",
            "precision:manage",
            "notifications:read",
            "notifications:manage",
            "carbon:read",
            "carbon:manage",
            "operations:read",
            "operations:manage",
            "quality:read",
            "quality:manage",
        ],
    },
}

AI_TASK_TYPES = ("crop_recommendation", "disease_detection")
DISEASE_SEVERITIES = ("healthy", "mild", "moderate", "severe")
SOIL_TESTING_METHODS = ("lab", "field_kit", "sensor")
SOIL_HEALTH_RATINGS = ("optimal", "moderate", "deficient", "critical")
LAB_REPORT_STATUSES = ("pending", "verified", "rejected")
IRRIGATION_METHODS = ("Drip", "Sprinkler", "Flood", "Furrow", "Canal", "Manual")
IRRIGATION_STATUSES = ("active", "paused", "completed", "cancelled")
IRRIGATION_FREQUENCIES = ("daily", "alternate_days", "every_3_days", "weekly", "custom")
WATER_SOURCES = ("borewell", "canal", "rain_harvest", "drip_tank", "river", "municipal", "other")
BUDGET_PERIODS = ("weekly", "monthly", "seasonal")
INVENTORY_UNITS = ("kg", "grams", "packets", "bags", "liters", "ml", "tonnes")
STOCK_TX_TYPES = ("stock_in", "sowing_issue", "field_use", "adjustment", "spoilage", "return")
INVENTORY_STOCK_STATUSES = ("in_stock", "low_stock", "out_of_stock", "expired")
FERTILIZER_CATEGORIES = (
    "nitrogenous",
    "phosphatic",
    "potassic",
    "npk_complex",
    "organic",
    "micronutrient",
    "biofertilizer",
    "crop_protection",
)
HAZARD_LEVELS = ("non_hazardous", "caution", "corrosive", "flammable", "toxic")
PO_STATUSES = ("draft", "ordered", "received", "cancelled")
PO_ITEM_TYPES = ("seed", "fertilizer", "other")
EQUIPMENT_CATEGORIES = (
    "tractor",
    "harvester",
    "rotavator",
    "sprayer",
    "seeder",
    "irrigation_pump",
    "drone",
    "trailer",
    "thresher",
    "other",
)
EQUIPMENT_CONDITIONS = ("excellent", "good", "fair", "maintenance_required", "out_of_service")
EQUIPMENT_STATUSES = ("available", "booked", "rented_out", "maintenance", "retired")
BOOKING_STATUSES = ("requested", "approved", "active", "returned", "completed", "cancelled", "rejected")
BOOKING_RATE_TYPES = ("hourly", "daily")
PAYMENT_METHODS = ("upi", "bank_transfer", "cash", "card", "wallet")
SETTLEMENT_STATUSES = ("pending", "deposit_held", "settled", "refunded", "disputed")
MARKETPLACE_CATEGORIES = (
    "grains",
    "pulses",
    "oilseeds",
    "vegetables",
    "fruits",
    "spices",
    "dairy",
    "organic_inputs",
    "other",
)
QUALITY_GRADES = ("Grade A", "Grade B", "Export Grade", "Fair Average Quality")
LISTING_STATUSES = ("active", "paused", "sold_out", "expired", "archived")
MARKETPLACE_ORDER_STATUSES = ("placed", "confirmed", "packed", "dispatched", "delivered", "cancelled")
MARKETPLACE_PAYMENT_STATUSES = ("pending", "paid", "settled_to_farmer", "refunded", "failed")
FINANCE_ENTRY_TYPES = ("income", "expense")
FINANCE_CATEGORIES = (
    "seeds",
    "fertilizer",
    "pesticides",
    "labor",
    "irrigation",
    "equipment_rental",
    "fuel_maintenance",
    "harvest_sale",
    "subsidy",
    "transport",
    "utilities",
    "other",
)
SCHEME_CATEGORIES = (
    "income_support",
    "micro_irrigation",
    "crop_insurance",
    "mechanization",
    "soil_health",
    "organic_farming",
    "credit_interest",
    "other",
)
SCHEME_APPLICATION_STATUSES = ("submitted", "under_review", "approved", "disbursed", "rejected")
CONSULTATION_TOPICS = ("crop_disease", "soil_nutrition", "irrigation_plan", "pest_control", "seed_selection", "harvest_timing", "other")
CONSULTATION_STATUSES = ("requested", "scheduled", "in_progress", "resolved", "cancelled")
CONSULTATION_MODES = ("chat", "video", "phone", "field_visit")
COMMUNITY_CATEGORIES = (
    "crop_care",
    "soil_water",
    "pests_diseases",
    "machinery_tips",
    "market_prices",
    "organic_practices",
    "success_story",
    "general",
)
VEHICLE_TYPES = ("pickup_van", "mini_truck", "refrigerated_van", "tractor_trailer", "heavy_truck")
VEHICLE_STATUSES = ("available", "on_trip", "maintenance", "retired")
SHIPMENT_STATUSES = ("scheduled", "picked_up", "in_transit", "out_for_delivery", "delivered", "cancelled")

IOT_DEVICE_TYPES = (
    "soil_moisture",
    "weather_node",
    "water_flow",
    "ec_ph_probe",
    "cold_storage_probe",
)
IOT_DEVICE_STATUSES = ("online", "offline", "maintenance", "decommissioned")
IOT_METRIC_KEYS = (
    "soil_moisture_pct",
    "soil_temp_c",
    "soil_ec_ds_m",
    "soil_ph",
    "air_temp_c",
    "humidity_pct",
    "rainfall_mm",
    "water_flow_lpm",
    "battery_pct",
)
IOT_RULE_OPERATORS = ("gt", "gte", "lt", "lte", "outside_range")
IOT_SEVERITIES = ("info", "warning", "critical")

WEATHER_RECORD_KINDS = ("observed", "forecast")
WEATHER_SPRAY_STATUSES = ("optimal", "caution", "unsafe")
WEATHER_ADVISORY_TYPES = (
    "frost_warning",
    "heatwave_alert",
    "heavy_rain_drainage",
    "spray_drift_hazard",
    "high_evapotranspiration",
    "drought_watch",
)
PRECISION_ZONE_CLASSES = ("high_vigor", "moderate_vigor", "stress_dry", "saline_patch", "waterlogged")
PRECISION_VRA_INPUTS = (
    "nitrogen_urea",
    "phosphorus_dap",
    "potash_mop",
    "lime_gypsum",
    "seed_rate",
    "micronutrient_zn",
)
NOTIFICATION_SEVERITIES = ("info", "warning", "critical")
NOTIFICATION_CHANNELS = ("in_app", "digest", "sms", "email")
NOTIFICATION_CATEGORIES = (
    "weather",
    "iot",
    "disease",
    "inventory",
    "cold_chain",
    "finance",
    "automation",
    "system",
)
DIGEST_FREQUENCIES = ("realtime", "daily", "weekly")
AUTOMATION_TRIGGERS = (
    "weather_advisory",
    "disease_outbreak",
    "low_inventory",
    "loan_maturing",
    "cold_chain_excursion",
)
AUTOMATION_ACTIONS = (
    "create_notification",
    "schedule_scouting_mission",
    "pause_irrigation_schedule",
)
REPORT_DOMAINS = (
    "executive_summary",
    "farm_compliance",
    "financial_audit",
    "iot_reliability",
    "quota_utilization",
)
REPORT_CADENCES = ("on_demand", "daily", "weekly", "monthly")

SELF_REGISTER_ROLES = ("farmer", "agronomist", "field_officer")
ALL_ROLES = tuple(ROLE_DEFINITIONS.keys())

ALL_PERMISSIONS = sorted({perm for cfg in ROLE_DEFINITIONS.values() for perm in cfg["permissions"]})

SOIL_TYPES = ("Alluvial", "Black Cotton", "Clay", "Loamy", "Red", "Sandy", "Silty", "Peaty")
CARBON_PRACTICE_TYPES = (
    "no_till",
    "cover_cropping",
    "biochar_application",
    "compost_mulching",
    "agroforestry",
    "drip_fertigation",
)
CARBON_BATCH_STATUSES = ("minted", "verified", "retired")
FIELD_TASK_TYPES = (
    "land_prep",
    "sowing",
    "irrigation",
    "fertilization",
    "spraying",
    "scouting",
    "weeding",
    "harvest",
)
FIELD_TASK_STATUSES = ("scheduled", "in_progress", "completed", "overdue", "cancelled")
FIELD_TASK_PRIORITIES = ("low", "normal", "high", "urgent")
ASSAY_STANDARDS = ("AGMARK", "FSSAI", "ISO-22000", "Export-GlobalGAP")
MILLING_PROCESS_TYPES = ("cleaned_graded", "milled_polished", "cold_sorted")
IRRIGATION_TYPES = ("Drip", "Sprinkler", "Flood", "Rainfed", "Canal", "Borewell", "Manual")
PLOT_STATUSES = ("active", "preparing", "fallow", "harvested")
OWNERSHIP_TYPES = ("owned", "leased", "cooperative")
