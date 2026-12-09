"""Unit tests for Agro-Climatic Zones & Equipment TCO Engineering Catalog."""

from agrimind.services.agroclimatic_zones_service import AGRO_CLIMATIC_ZONES, lookup_zone_by_state
from agrimind.services.equipment_telemetry_catalog import EQUIPMENT_ENGINEERING_CATALOG, compute_equipment_tco


def test_zones_and_equipment_tco():
    assert len(AGRO_CLIMATIC_ZONES) == 15
    pb = lookup_zone_by_state("Punjab")
    assert pb[0]["zone_code"] == "trans_gangetic"

    assert len(EQUIPMENT_ENGINEERING_CATALOG) >= 20
    tco = compute_equipment_tco("COMB-SP", annual_hours=500, target_area_ha=40)
    assert tco["total_cost_per_hour_inr"] > 1500
    assert tco["cost_per_hectare_inr"] > 1000
