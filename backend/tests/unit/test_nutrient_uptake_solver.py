"""Unit tests for nutrient uptake and least-cost fertilizer blend optimizer."""

from ml.inference.nutrient_uptake_solver import (
    SoilNutrientState,
    optimize_field_nutrition,
    ph_availability_factor,
)


def test_ph_lockup_reduces_phosphorus_and_zinc_availability():
    neutral = ph_availability_factor(6.7)
    alkaline = ph_availability_factor(8.6)
    acidic = ph_availability_factor(4.8)
    assert neutral["P2O5"] > alkaline["P2O5"]
    assert neutral["P2O5"] > acidic["P2O5"]
    assert neutral["Zn"] > alkaline["Zn"]


def test_fertilizer_blend_meets_deficit_and_splits_urea():
    soil = SoilNutrientState(
        available_n_kg_ha=140.0,
        available_p_kg_ha=12.0,
        available_k_kg_ha=110.0,
        available_s_kg_ha=6.0,
        available_zn_ppm=0.3,
        ph=7.9,
        organic_carbon_pct=0.45,
    )
    plan = optimize_field_nutrition("rice", target_yield_t_ha=6.0, soil=soil, area_ha=2.5)
    assert plan["total_field_deficit_kg"]["N"] > 0
    assert plan["fertilizer_blend"]["total_estimated_cost_inr"] > 0
    items = {item["code"]: item["quantity_kg"] for item in plan["fertilizer_blend"]["line_items"]}
    assert items.get("UREA", 0) > 0
    assert items.get("MOP", 0) > 0
    assert items.get("ZINC_SULFATE", 0) > 0
    split_urea = sum(stage.get("UREA_kg", 0.0) for stage in plan["fertilizer_blend"]["split_schedule"])
    assert abs(split_urea - items["UREA"]) < 0.1
