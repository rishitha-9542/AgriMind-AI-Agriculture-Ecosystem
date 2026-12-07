"""Deterministic agronomic soil and environmental parameter analyzer."""


def analyze_soil_and_environment(
    nitrogen: float,
    phosphorus: float,
    potassium: float,
    ph: float,
    temperature_c: float,
    humidity_pct: float,
    rainfall_mm: float,
) -> dict:
    """Evaluate soil nutrients, pH, and climate parameters against standard agronomic ranges."""
    parameters = {}

    def classify_range(val: float, low: float, high: float, unit: str, low_msg: str, opt_msg: str, high_msg: str) -> dict:
        if val < low:
            return {"value": val, "unit": unit, "status": "low", "note": low_msg}
        if val > high:
            return {"value": val, "unit": unit, "status": "high", "note": high_msg}
        return {"value": val, "unit": unit, "status": "optimal", "note": opt_msg}

    parameters["nitrogen"] = classify_range(
        nitrogen,
        40,
        120,
        "kg/ha",
        "Nitrogen deficiency risk; consider compost, urea, or legume rotation.",
        "Nitrogen level is within optimal vegetative growth range.",
        "Excess nitrogen may cause excessive foliage or lodging; avoid extra N top-dressing.",
    )
    parameters["phosphorus"] = classify_range(
        phosphorus,
        25,
        80,
        "kg/ha",
        "Low phosphorus may limit root establishment; consider DAP or rock phosphate.",
        "Phosphorus level supports healthy root and flower development.",
        "Elevated phosphorus; avoid excess phosphatic fertilizer to prevent micronutrient lockup.",
    )
    parameters["potassium"] = classify_range(
        potassium,
        25,
        120,
        "kg/ha",
        "Low potassium reduces drought and disease resilience; consider MOP or wood ash.",
        "Potassium level is adequate for water regulation and grain filling.",
        "High potassium availability; monitor magnesium/calcium balance.",
    )

    if ph < 5.5:
        ph_status, ph_note = "acidic", "Strongly acidic soil; agricultural lime application may improve nutrient uptake."
    elif ph > 7.8:
        ph_status, ph_note = "alkaline", "Alkaline soil; organic matter or gypsum may help availability of Fe/Zn."
    else:
        ph_status, ph_note = "optimal", "Soil pH is favorable for most staple and horticultural crops."
    parameters["ph"] = {"value": ph, "unit": "pH", "status": ph_status, "note": ph_note}

    parameters["temperature_c"] = classify_range(
        temperature_c,
        15,
        35,
        "°C",
        "Cool ambient temperature favors temperate/rabi crops.",
        "Temperature is favorable for warm-season and broad-acre cultivation.",
        "High heat stress conditions; prioritize heat-tolerant varieties and mulching.",
    )
    parameters["humidity_pct"] = classify_range(
        humidity_pct,
        35,
        85,
        "%",
        "Dry air increases evapotranspiration; schedule regular irrigation.",
        "Humidity supports balanced transpiration.",
        "High humidity elevates fungal leaf disease pressure; ensure canopy airflow.",
    )
    parameters["rainfall_mm"] = classify_range(
        rainfall_mm,
        50,
        250,
        "mm",
        "Low rainfall requires supplemental irrigation planning.",
        "Moderate rainfall aligns with rainfed and irrigated field crops.",
        "Heavy rainfall; ensure plot drainage to prevent waterlogging.",
    )

    optimal_count = sum(1 for item in parameters.values() if item["status"] == "optimal")
    return {
        "parameters": parameters,
        "optimal_parameter_count": optimal_count,
        "total_parameters": len(parameters),
        "fertility_summary": (
            "Balanced soil & climate profile"
            if optimal_count >= 5
            else "Moderate parameter adjustments recommended"
            if optimal_count >= 3
            else "Targeted soil and irrigation management recommended"
        ),
    }
