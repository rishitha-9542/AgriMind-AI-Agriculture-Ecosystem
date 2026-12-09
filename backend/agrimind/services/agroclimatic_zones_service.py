"""15 Agro-Climatic Zones regional crop, soil, rainfall & risk recommendation engine."""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class AgroClimaticZoneSpec:
    zone_code: str
    zone_name: str
    states: tuple[str, ...]
    mean_annual_rainfall_mm: int
    dominant_soil: str
    recommended_crops: tuple[str, ...]
    primary_climate_risk: str


def _build_zones() -> dict[str, AgroClimaticZoneSpec]:
    rows = [('western_himalayan', 'Western Himalayan Region', ['Jammu & Kashmir', 'Himachal Pradesh', 'Uttarakhand'], 1150, 'Acidic mountain podzol', ['apple', 'wheat', 'maize', 'potato', 'oats'], 'Frost & steep slope erosion'), ('eastern_himalayan', 'Eastern Himalayan Region', ['Sikkim', 'Arunachal Pradesh', 'Assam Hills'], 2400, 'Acidic red loamy', ['rice', 'ginger', 'turmeric', 'cardamom_green', 'maize'], 'High rainfall acidity & leaching'), ('lower_gangetic', 'Lower Gangetic Plains', ['West Bengal'], 1650, 'Alluvial', ['rice', 'jute', 'potato', 'mustard', 'lentil'], 'Waterlogging & cyclone flooding'), ('middle_gangetic', 'Middle Gangetic Plains', ['Eastern UP', 'Bihar'], 1180, 'Alluvial calcareous', ['rice', 'wheat', 'maize', 'sugarcane', 'chickpea'], 'Floods & late-sown heat stress'), ('upper_gangetic', 'Upper Gangetic Plains', ['Western UP', 'Uttarakhand Plains'], 880, 'Alluvial', ['wheat', 'sugarcane', 'rice', 'potato', 'mustard'], 'Groundwater overdraft'), ('trans_gangetic', 'Trans-Gangetic Plains', ['Punjab', 'Haryana', 'Delhi'], 620, 'Alluvial', ['wheat', 'rice', 'cotton', 'maize', 'mustard'], 'Aquifer depletion & residue burning'), ('eastern_plateau', 'Eastern Plateau & Hills', ['Jharkhand', 'Chhattisgarh', 'Odisha Interior'], 1320, 'Red & Yellow', ['rice', 'pigeonpea', 'finger_millet', 'groundnut', 'maize'], 'Acidic upland moisture stress'), ('central_plateau', 'Central Plateau & Hills', ['MP', 'Bundelkhand', 'Eastern Rajasthan'], 860, 'Black Cotton & Red', ['soybean', 'wheat', 'chickpea', 'mustard', 'garlic'], 'Terminal drought & run-off'), ('western_plateau', 'Western Plateau & Hills', ['Maharashtra', 'Malwa'], 760, 'Black Cotton (Vertisol)', ['cotton', 'soybean', 'sugarcane', 'grape', 'onion', 'pomegranate'], 'Dry spells & soil cracking'), ('southern_plateau', 'Southern Plateau & Hills', ['Telangana', 'Karnataka', 'Interior TN', 'Rayalaseema'], 720, 'Red & Black', ['cotton', 'groundnut', 'sorghum', 'chilli', 'turmeric', 'tomato'], 'Erratic monsoon & borewell stress'), ('east_coast_plains', 'East Coast Plains & Hills', ['Coastal Odisha', 'Coastal AP', 'Coastal TN'], 1150, 'Coastal Alluvial', ['rice', 'groundnut', 'blackgram', 'banana', 'sesame'], 'Cyclones & coastal salinity'), ('west_coast_plains', 'West Coast Plains & Ghats', ['Konkan', 'Coastal Karnataka', 'Kerala'], 2850, 'Lateritic', ['rice', 'mango', 'banana', 'black_pepper', 'ginger'], 'Heavy rain leaching & fungal blights'), ('gujarat_plains', 'Gujarat Plains & Hills', ['Gujarat'], 680, 'Medium Black & Sandy', ['cotton', 'groundnut', 'cumin', 'castor', 'wheat', 'pearl_millet'], 'Salinity ingress & heat'), ('western_dry', 'Western Dry Region', ['Western Rajasthan'], 310, 'Arid Sandy', ['pearl_millet', 'cluster_bean', 'cumin', 'sesame', 'mustard'], 'Severe drought & wind erosion'), ('island_region', 'Island Region', ['Andaman & Nicobar', 'Lakshadweep'], 3000, 'Coastal Sandy & Loam', ['rice', 'banana', 'black_pepper', 'ginger'], 'Cyclone wind & salt spray')]
    return {
        r[0]: AgroClimaticZoneSpec(
            zone_code=r[0],
            zone_name=r[1],
            states=tuple(r[2]),
            mean_annual_rainfall_mm=r[3],
            dominant_soil=r[4],
            recommended_crops=tuple(r[5]),
            primary_climate_risk=r[6],
        )
        for r in rows
    }


AGRO_CLIMATIC_ZONES: dict[str, AgroClimaticZoneSpec] = _build_zones()


def lookup_zone_by_state(state_name: str) -> list[dict]:
    """Match agro-climatic zones intersecting a state or region name."""
    q = state_name.strip().lower()
    matches = []
    for z in AGRO_CLIMATIC_ZONES.values():
        if any(q in st.lower() for st in z.states) or q in z.zone_name.lower():
            matches.append(asdict(z))
    return matches or [asdict(z) for z in AGRO_CLIMATIC_ZONES.values()]
