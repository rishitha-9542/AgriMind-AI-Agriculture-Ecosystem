"""Regional disease outbreak epidemiology & FRAC anti-resistance spray scheduling engine."""

from __future__ import annotations

DISEASE_TREATMENT_MATRIX: dict[str, dict] = {
    "late_blight": {
        "pathogen": "Phytophthora infestans",
        "humidity_threshold": 78.0,
        "temp_band": (15.0, 26.0),
        "rotations": [
            {"step": 1, "agent": "Copper Oxychloride 50% WP", "frac_code": "M01", "dose": "2.5 g/L", "interval_days": 7},
            {"step": 2, "agent": "Cymoxanil + Mancozeb", "frac_code": "27+M03", "dose": "2.0 g/L", "interval_days": 7},
            {"step": 3, "agent": "Bacillus subtilis bio-fungicide", "frac_code": "BM02", "dose": "5.0 ml/L", "interval_days": 10},
        ],
    },
    "early_blight": {
        "pathogen": "Alternaria solani",
        "humidity_threshold": 70.0,
        "temp_band": (22.0, 32.0),
        "rotations": [
            {"step": 1, "agent": "Mancozeb 75% WP", "frac_code": "M03", "dose": "2.0 g/L", "interval_days": 8},
            {"step": 2, "agent": "Azoxystrobin 23% SC", "frac_code": "11", "dose": "1.0 ml/L", "interval_days": 10},
            {"step": 3, "agent": "Copper Hydroxide 77% WP", "frac_code": "M01", "dose": "2.0 g/L", "interval_days": 10},
        ],
    },
    "powdery_mildew": {
        "pathogen": "Erysiphe necator",
        "humidity_threshold": 60.0,
        "temp_band": (20.0, 30.0),
        "rotations": [
            {"step": 1, "agent": "Wettable Sulfur 80% WP", "frac_code": "M02", "dose": "2.0 g/L", "interval_days": 7},
            {"step": 2, "agent": "Tebuconazole 25.9% EC", "frac_code": "3", "dose": "1.0 ml/L", "interval_days": 12},
            {"step": 3, "agent": "Azadirachtin 1500 ppm", "frac_code": "Bio", "dose": "3.0 ml/L", "interval_days": 7},
        ],
    },
    "leaf_rust": {
        "pathogen": "Puccinia triticina",
        "humidity_threshold": 68.0,
        "temp_band": (18.0, 28.0),
        "rotations": [
            {"step": 1, "agent": "Propiconazole 25% EC", "frac_code": "3", "dose": "1.0 ml/L", "interval_days": 12},
            {"step": 2, "agent": "Azoxystrobin + Tebuconazole", "frac_code": "11+3", "dose": "1.2 ml/L", "interval_days": 14},
            {"step": 3, "agent": "Mancozeb 75% WP", "frac_code": "M03", "dose": "2.5 g/L", "interval_days": 10},
        ],
    },
}

DEFAULT_PROTOCOL = {
    "pathogen": "General Fungal/Bacterial Complex",
    "humidity_threshold": 72.0,
    "temp_band": (18.0, 32.0),
    "rotations": [
        {"step": 1, "agent": "Neem Azadirachtin 1500 ppm", "frac_code": "Bio", "dose": "3.0 ml/L", "interval_days": 7},
        {"step": 2, "agent": "Copper Oxychloride 50% WP", "frac_code": "M01", "dose": "2.5 g/L", "interval_days": 10},
        {"step": 3, "agent": "Trichoderma viride foliar suspension", "frac_code": "BM02", "dose": "4.0 g/L", "interval_days": 10},
    ],
}


def _match_disease_key(disease_name: str) -> str:
    norm = disease_name.strip().lower().replace(" ", "_")
    for key in DISEASE_TREATMENT_MATRIX:
        if key in norm or norm in key:
            return key
    return norm


def compute_epidemic_risk_index(
    disease_name: str,
    confirmed_cases: int,
    avg_humidity_pct: float = 70.0,
    avg_temp_c: float = 25.0,
) -> dict:
    """Compute outbreak epidemic index (0-100) using verified case counts + micro-climate."""
    key = _match_disease_key(disease_name)
    profile = DISEASE_TREATMENT_MATRIX.get(key, DEFAULT_PROTOCOL)

    base_case_score = min(55.0, confirmed_cases * 14.0)
    humid_bonus = 25.0 if avg_humidity_pct >= profile["humidity_threshold"] else 10.0
    t_low, t_high = profile["temp_band"]
    temp_bonus = 18.0 if t_low <= avg_temp_c <= t_high else 6.0

    weather_factor = round((humid_bonus + temp_bonus) / 43.0, 2)
    risk_score = round(min(99.0, max(12.0, base_case_score + humid_bonus + temp_bonus)), 2)

    if risk_score >= 75.0:
        tier = "critical"
    elif risk_score >= 50.0:
        tier = "high"
    elif risk_score >= 30.0:
        tier = "moderate"
    else:
        tier = "low"

    return {
        "epidemic_risk_score": risk_score,
        "severity_tier": tier,
        "weather_risk_factor": weather_factor,
        "pathogen": profile["pathogen"],
    }


def generate_frac_rotation_schedule(disease_name: str, spray_window_status: str = "optimal") -> dict:
    """Build non-repeating FRAC/IRAC mode-of-action preventive spray steps."""
    key = _match_disease_key(disease_name)
    profile = DISEASE_TREATMENT_MATRIX.get(key, DEFAULT_PROTOCOL)

    steps = []
    frac_codes = []
    cumulative_day = 0 if spray_window_status == "optimal" else 1
    for item in profile["rotations"]:
        steps.append(
            {
                "step": item["step"],
                "agent": item["agent"],
                "frac_code": item["frac_code"],
                "dose": item["dose"],
                "scheduled_day_offset": cumulative_day,
                "completed": False,
                "note": "Hold spraying if wind > 18 km/h or rain > 5 mm."
                if item["step"] == 1 and spray_window_status != "optimal"
                else "Apply uniformly to upper and lower leaf surfaces.",
            }
        )
        frac_codes.append(item["frac_code"])
        cumulative_day += item["interval_days"]

    return {
        "pathogen": profile["pathogen"],
        "steps": steps,
        "frac_codes_used": frac_codes,
        "total_steps_count": len(steps),
    }
