"""Anaerobic silage fermentation pH trajectory & bunk-life aerobic stability model."""

from __future__ import annotations


def evaluate_silage_fermentation(
    crop_type: str,
    dry_matter_pct: float,
    wsc_pct_dm: float,
    buffering_capacity_meq_100g: float = 35.0,
    ambient_temp_c: float = 28.0,
) -> dict:
    """Evaluate ensiling suitability, target lactic pH, and DM spoilage loss risk."""
    dm = max(15.0, min(65.0, float(dry_matter_pct)))
    wsc = max(1.0, min(25.0, float(wsc_pct_dm)))
    bc = max(10.0, float(buffering_capacity_meq_100g))

    # Weissbach Fermentation Coefficient FC = DM% + 8 * (WSC / BC)
    fc = dm + 8.0 * (wsc / (bc / 10.0))
    if dm < 26.0:
        clostridial_risk = "high_butyric_effluent_risk"
        target_ph = 4.4
    elif dm > 42.0:
        clostridial_risk = "aerobic_heating_mold_risk"
        target_ph = 4.6
    else:
        clostridial_risk = "low_optimal_lactic"
        target_ph = 3.9

    predicted_final_ph = round(max(3.7, min(5.4, target_ph + max(0.0, (45.0 - fc) * 0.04))), 2)
    bunk_stability_hours = round(max(12.0, 96.0 - max(0.0, dm - 35.0) * 1.8 - max(0.0, ambient_temp_c - 20.0) * 2.1), 1)

    return {
        "crop_type": crop_type,
        "dry_matter_pct": round(dm, 2),
        "fermentation_coefficient_fc": round(fc, 2),
        "predicted_final_ph": predicted_final_ph,
        "risk_classification": clostridial_risk,
        "ensiling_grade": "excellent" if fc >= 45.0 and 28.0 <= dm <= 40.0 else ("good" if fc >= 35.0 else "inoculant_molasses_required"),
        "aerobic_bunk_stability_hours": bunk_stability_hours,
    }
