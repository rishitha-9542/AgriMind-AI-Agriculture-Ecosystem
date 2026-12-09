"""Comprehensive 45-Crop Scientific Agronomy Parameter Catalog & Multi-Criteria Matcher."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Sequence


@dataclass(frozen=True)
class CropAgronomySpec:
    crop_key: str
    botanical_name: str
    family: str
    category: str
    seasons: tuple[str, ...]
    gdd_base_c: float
    gdd_maturity: int
    kc_stages: tuple[float, float, float, float]
    root_depth_m: float
    uptake_npk_per_tonne: tuple[float, float, float]
    optimal_ph_range: tuple[float, float]
    max_ec_threshold_ds_m: float
    frost_critical_c: float
    heat_stress_c: float
    seasonal_water_mm: int
    rotation_group: str


def _build_catalog() -> dict[str, CropAgronomySpec]:
    rows = [('rice', 'Oryza sativa', 'Poaceae', 'cereal', ['kharif', 'rabi'], 10.0, 2100, 1.05, 1.15, 1.2, 0.9, 0.6, 22.0, 11.0, 28.0, 5.2, 7.8, 3.0, 8.0, 38.0, 1250, 'cereal_wet'), ('wheat', 'Triticum aestivum', 'Poaceae', 'cereal', ['rabi'], 4.5, 1750, 0.35, 0.75, 1.15, 0.45, 1.2, 25.0, 10.5, 24.0, 6.0, 8.2, 6.0, -4.0, 33.0, 480, 'cereal_cool'), ('maize', 'Zea mays', 'Poaceae', 'cereal', ['kharif', 'rabi', 'zaid'], 10.0, 1650, 0.3, 0.7, 1.2, 0.6, 1.1, 24.0, 12.0, 26.0, 5.8, 7.8, 1.7, 2.0, 37.0, 620, 'cereal_warm'), ('sorghum', 'Sorghum bicolor', 'Poaceae', 'millet', ['kharif', 'rabi'], 10.0, 1800, 0.35, 0.75, 1.1, 0.55, 1.4, 21.0, 9.5, 25.0, 5.5, 8.3, 6.8, 4.0, 40.0, 450, 'millet'), ('pearl_millet', 'Pennisetum glaucum', 'Poaceae', 'millet', ['kharif', 'zaid'], 10.0, 1450, 0.3, 0.7, 1.05, 0.45, 1.3, 20.0, 8.5, 22.0, 5.5, 8.5, 6.0, 6.0, 42.0, 350, 'millet'), ('finger_millet', 'Eleusine coracana', 'Poaceae', 'millet', ['kharif'], 10.0, 1600, 0.35, 0.72, 1.05, 0.5, 0.9, 19.0, 8.0, 20.0, 5.0, 8.0, 4.5, 6.0, 38.0, 400, 'millet'), ('barley', 'Hordeum vulgare', 'Poaceae', 'cereal', ['rabi'], 4.0, 1550, 0.35, 0.75, 1.15, 0.4, 1.1, 22.0, 9.0, 21.0, 6.2, 8.5, 8.0, -5.0, 32.0, 380, 'cereal_cool'), ('oats', 'Avena sativa', 'Poaceae', 'cereal', ['rabi'], 4.0, 1500, 0.35, 0.75, 1.15, 0.45, 1.0, 21.0, 9.0, 23.0, 5.5, 7.5, 5.0, -3.0, 31.0, 420, 'cereal_cool'), ('chickpea', 'Cicer arietinum', 'Fabaceae', 'pulse', ['rabi'], 5.0, 1500, 0.4, 0.75, 1.05, 0.35, 1.1, 18.0, 12.0, 20.0, 6.0, 8.2, 3.0, 0.0, 33.0, 340, 'legume_cool'), ('pigeonpea', 'Cajanus cajan', 'Fabaceae', 'pulse', ['kharif'], 10.0, 2400, 0.35, 0.75, 1.1, 0.45, 1.6, 22.0, 11.0, 21.0, 5.5, 8.0, 2.5, 5.0, 38.0, 550, 'legume_warm'), ('mungbean', 'Vigna radiata', 'Fabaceae', 'pulse', ['kharif', 'zaid'], 10.0, 1100, 0.4, 0.75, 1.05, 0.4, 0.7, 19.0, 10.0, 18.0, 6.0, 7.8, 1.8, 7.0, 39.0, 320, 'legume_warm'), ('blackgram', 'Vigna mungo', 'Fabaceae', 'pulse', ['kharif', 'rabi'], 10.0, 1150, 0.4, 0.75, 1.05, 0.4, 0.7, 19.5, 10.0, 18.5, 5.8, 7.8, 2.0, 7.0, 38.0, 340, 'legume_warm'), ('lentil', 'Lens culinaris', 'Fabaceae', 'pulse', ['rabi'], 4.5, 1350, 0.4, 0.72, 1.05, 0.35, 0.8, 17.5, 10.5, 18.0, 6.0, 8.0, 2.2, -2.0, 32.0, 300, 'legume_cool'), ('field_pea', 'Pisum sativum', 'Fabaceae', 'pulse', ['rabi'], 4.5, 1300, 0.5, 0.8, 1.15, 0.5, 0.8, 18.0, 10.0, 19.0, 6.0, 7.5, 2.5, -2.0, 30.0, 360, 'legume_cool'), ('soybean', 'Glycine max', 'Fabaceae', 'oilseed', ['kharif'], 10.0, 1750, 0.4, 0.8, 1.15, 0.5, 1.0, 32.0, 16.0, 36.0, 6.0, 7.5, 5.0, 3.0, 36.0, 560, 'legume_warm'), ('groundnut', 'Arachis hypogaea', 'Fabaceae', 'oilseed', ['kharif', 'rabi'], 11.0, 1850, 0.4, 0.75, 1.15, 0.6, 0.9, 35.0, 14.0, 28.0, 5.8, 7.4, 3.2, 6.0, 37.0, 540, 'legume_warm'), ('mustard', 'Brassica juncea', 'Brassicaceae', 'oilseed', ['rabi'], 5.0, 1550, 0.35, 0.75, 1.15, 0.45, 1.1, 28.0, 12.0, 24.0, 6.0, 8.2, 4.5, -1.0, 32.0, 330, 'brassica'), ('sunflower', 'Helianthus annuus', 'Asteraceae', 'oilseed', ['kharif', 'rabi', 'zaid'], 8.0, 1600, 0.35, 0.75, 1.15, 0.35, 1.3, 26.0, 12.5, 32.0, 6.0, 8.0, 4.8, 2.0, 37.0, 520, 'aster'), ('sesame', 'Sesamum indicum', 'Pedaliaceae', 'oilseed', ['kharif', 'zaid'], 12.0, 1450, 0.35, 0.7, 1.1, 0.35, 0.9, 24.0, 10.0, 20.0, 5.5, 8.0, 3.0, 8.0, 40.0, 380, 'oilseed_warm'), ('castor', 'Ricinus communis', 'Euphorbiaceae', 'oilseed', ['kharif'], 12.0, 2300, 0.35, 0.75, 1.15, 0.55, 1.6, 28.0, 11.0, 24.0, 5.5, 8.2, 4.0, 5.0, 40.0, 580, 'oilseed_warm'), ('cotton', 'Gossypium hirsutum', 'Malvaceae', 'fiber', ['kharif'], 12.0, 2450, 0.35, 0.75, 1.15, 0.7, 1.5, 42.0, 18.0, 45.0, 5.8, 8.4, 7.7, 4.0, 40.0, 780, 'malvaceae'), ('jute', 'Corchorus olitorius', 'Malvaceae', 'fiber', ['kharif'], 12.0, 1900, 0.45, 0.8, 1.15, 0.65, 1.0, 25.0, 11.0, 30.0, 5.5, 7.5, 2.5, 8.0, 38.0, 850, 'malvaceae'), ('sugarcane', 'Saccharum officinarum', 'Poaceae', 'sugar', ['kharif', 'rabi'], 12.0, 4200, 0.4, 0.85, 1.25, 0.75, 1.6, 1.9, 0.9, 2.6, 5.5, 8.2, 1.7, 3.0, 40.0, 1750, 'perennial_grass'), ('potato', 'Solanum tuberosum', 'Solanaceae', 'tuber', ['rabi'], 7.0, 1450, 0.5, 0.8, 1.15, 0.75, 0.6, 5.5, 2.4, 8.0, 5.2, 6.8, 1.7, 0.0, 30.0, 520, 'solanaceae'), ('tomato', 'Solanum lycopersicum', 'Solanaceae', 'vegetable', ['kharif', 'rabi', 'zaid'], 10.0, 1650, 0.6, 0.85, 1.15, 0.8, 0.8, 3.2, 1.3, 4.8, 5.8, 7.2, 2.5, 2.0, 35.0, 580, 'solanaceae'), ('brinjal', 'Solanum melongena', 'Solanaceae', 'vegetable', ['kharif', 'rabi'], 10.0, 1850, 0.6, 0.85, 1.1, 0.8, 0.9, 3.5, 1.4, 4.5, 5.5, 7.5, 1.8, 4.0, 37.0, 600, 'solanaceae'), ('chilli', 'Capsicum annuum', 'Solanaceae', 'spice', ['kharif', 'rabi'], 10.0, 2000, 0.6, 0.85, 1.05, 0.85, 0.7, 4.2, 1.6, 5.5, 5.8, 7.4, 1.5, 4.0, 36.0, 560, 'solanaceae'), ('onion', 'Allium cepa', 'Amaryllidaceae', 'vegetable', ['kharif', 'rabi'], 6.0, 1550, 0.7, 0.85, 1.05, 0.85, 0.4, 4.0, 1.8, 4.5, 6.0, 7.5, 1.2, -1.0, 34.0, 480, 'allium'), ('garlic', 'Allium sativum', 'Amaryllidaceae', 'spice', ['rabi'], 5.0, 1600, 0.65, 0.82, 1.05, 0.75, 0.4, 4.8, 2.0, 4.2, 6.0, 7.5, 1.5, -2.0, 32.0, 440, 'allium'), ('cabbage', 'Brassica oleracea', 'Brassicaceae', 'vegetable', ['rabi'], 5.0, 1250, 0.7, 0.85, 1.05, 0.95, 0.5, 3.8, 1.4, 4.4, 6.0, 7.5, 1.8, -1.0, 29.0, 420, 'brassica'), ('cauliflower', 'Brassica oleracea botrytis', 'Brassicaceae', 'vegetable', ['rabi'], 5.0, 1300, 0.7, 0.85, 1.05, 0.95, 0.5, 4.0, 1.5, 4.6, 6.0, 7.5, 1.8, 0.0, 29.0, 430, 'brassica'), ('okra', 'Abelmoschus esculentus', 'Malvaceae', 'vegetable', ['kharif', 'zaid'], 12.0, 1350, 0.55, 0.8, 1.05, 0.75, 0.8, 4.5, 1.8, 5.0, 6.0, 7.6, 2.0, 6.0, 39.0, 460, 'malvaceae'), ('cucumber', 'Cucumis sativus', 'Cucurbitaceae', 'vegetable', ['zaid', 'kharif'], 10.0, 1100, 0.6, 0.8, 1.0, 0.75, 0.7, 2.8, 1.2, 4.0, 5.8, 7.2, 2.5, 5.0, 36.0, 420, 'cucurbit'), ('watermelon', 'Citrullus lanatus', 'Cucurbitaceae', 'fruit', ['zaid'], 12.0, 1450, 0.45, 0.75, 1.0, 0.75, 1.1, 2.4, 1.0, 3.8, 5.8, 7.4, 2.0, 6.0, 39.0, 480, 'cucurbit'), ('muskmelon', 'Cucumis melo', 'Cucurbitaceae', 'fruit', ['zaid'], 12.0, 1350, 0.5, 0.78, 1.05, 0.75, 1.0, 2.6, 1.1, 4.1, 6.0, 7.5, 2.2, 6.0, 39.0, 450, 'cucurbit'), ('banana', 'Musa paradisiaca', 'Musaceae', 'fruit', ['kharif', 'rabi'], 14.0, 4500, 0.5, 0.85, 1.15, 1.0, 0.7, 5.8, 1.6, 11.5, 5.8, 7.5, 1.2, 5.0, 38.0, 1650, 'perennial_fruit'), ('mango', 'Mangifera indica', 'Anacardiaceae', 'fruit', ['kharif'], 12.0, 3600, 0.6, 0.75, 0.9, 0.8, 2.0, 6.5, 2.0, 7.5, 5.5, 7.5, 1.5, 2.0, 42.0, 1050, 'orchard'), ('grape', 'Vitis vinifera', 'Vitaceae', 'fruit', ['rabi'], 10.0, 2200, 0.3, 0.65, 0.85, 0.45, 1.5, 5.0, 1.8, 6.8, 6.0, 7.8, 1.5, 0.0, 39.0, 750, 'orchard'), ('pomegranate', 'Punica granatum', 'Lythraceae', 'fruit', ['kharif', 'rabi'], 10.0, 2500, 0.4, 0.65, 0.85, 0.6, 1.4, 5.2, 2.0, 6.5, 6.0, 8.2, 4.0, 1.0, 42.0, 800, 'orchard'), ('papaya', 'Carica papaya', 'Caricaceae', 'fruit', ['kharif', 'zaid'], 14.0, 3200, 0.6, 0.85, 1.1, 0.95, 0.8, 4.5, 1.6, 7.0, 5.8, 7.2, 1.8, 5.0, 38.0, 1200, 'perennial_fruit'), ('turmeric', 'Curcuma longa', 'Zingiberaceae', 'spice', ['kharif'], 13.0, 2900, 0.45, 0.8, 1.1, 0.75, 0.6, 6.5, 2.4, 9.2, 5.5, 7.2, 1.5, 6.0, 37.0, 1150, 'rhizome'), ('ginger', 'Zingiber officinale', 'Zingiberaceae', 'spice', ['kharif'], 13.0, 2800, 0.45, 0.8, 1.1, 0.75, 0.5, 6.2, 2.2, 8.8, 5.5, 7.0, 1.4, 6.0, 35.0, 1200, 'rhizome'), ('coriander', 'Coriandrum sativum', 'Apiaceae', 'spice', ['rabi'], 6.0, 1300, 0.5, 0.8, 1.05, 0.45, 0.6, 20.0, 8.0, 18.0, 6.0, 8.0, 2.0, 0.0, 31.0, 340, 'apiaceae'), ('cumin', 'Cuminum cyminum', 'Apiaceae', 'spice', ['rabi'], 7.0, 1350, 0.4, 0.72, 1.0, 0.35, 0.6, 18.0, 7.5, 16.0, 6.5, 8.3, 3.0, 1.0, 33.0, 310, 'apiaceae'), ('alfalfa', 'Medicago sativa', 'Fabaceae', 'fodder', ['rabi', 'zaid'], 5.0, 1200, 0.4, 0.85, 1.2, 1.15, 1.8, 26.0, 6.5, 25.0, 6.4, 8.0, 2.0, -5.0, 37.0, 900, 'perennial_legume')]
    catalog: dict[str, CropAgronomySpec] = {}
    for item in rows:
        (
            key, bot, fam, cat, seasons, g_base, g_mat,
            kc1, kc2, kc3, kc4, root_m, n_t, p_t, k_t,
            ph_lo, ph_hi, ec_max, frost_c, heat_c, water_mm, rot_grp
        ) = item
        catalog[key] = CropAgronomySpec(
            crop_key=key,
            botanical_name=bot,
            family=fam,
            category=cat,
            seasons=tuple(seasons),
            gdd_base_c=g_base,
            gdd_maturity=g_mat,
            kc_stages=(kc1, kc2, kc3, kc4),
            root_depth_m=root_m,
            uptake_npk_per_tonne=(n_t, p_t, k_t),
            optimal_ph_range=(ph_lo, ph_hi),
            max_ec_threshold_ds_m=ec_max,
            frost_critical_c=frost_c,
            heat_stress_c=heat_c,
            seasonal_water_mm=water_mm,
            rotation_group=rot_grp,
        )
    return catalog


CROP_AGRONOMY_CATALOG: dict[str, CropAgronomySpec] = _build_catalog()


def list_catalog_crops(season: str | None = None, category: str | None = None) -> list[dict]:
    """Filter and return structured crop specifications."""
    results = []
    for spec in CROP_AGRONOMY_CATALOG.values():
        if season and season.lower() not in spec.seasons:
            continue
        if category and category.lower() != spec.category:
            continue
        results.append(asdict(spec))
    return results


def score_crop_suitability_matrix(
    soil_ph: float,
    soil_ec_ds_m: float,
    available_water_mm: float,
    season: str,
    prev_crop_key: str | None = None,
    top_k: int = 8,
) -> list[dict]:
    """Rank all catalog crops against soil pH, salinity EC, water budget, season, and rotation break."""
    prev_spec = CROP_AGRONOMY_CATALOG.get((prev_crop_key or "").strip().lower())
    season_norm = season.strip().lower()
    scored = []

    for spec in CROP_AGRONOMY_CATALOG.values():
        if season_norm and season_norm not in spec.seasons:
            continue
        score = 100.0
        reasons = []

        ph_lo, ph_hi = spec.optimal_ph_range
        if soil_ph < ph_lo:
            pen = min(40.0, (ph_lo - soil_ph) * 18.0)
            score -= pen
            reasons.append(f"pH {soil_ph} below optimal {ph_lo}")
        elif soil_ph > ph_hi:
            pen = min(40.0, (soil_ph - ph_hi) * 18.0)
            score -= pen
            reasons.append(f"pH {soil_ph} above optimal {ph_hi}")

        if soil_ec_ds_m > spec.max_ec_threshold_ds_m:
            pen = min(45.0, (soil_ec_ds_m - spec.max_ec_threshold_ds_m) * 14.0)
            score -= pen
            reasons.append(f"Salinity EC {soil_ec_ds_m} exceeds tolerance {spec.max_ec_threshold_ds_m}")

        if available_water_mm < spec.seasonal_water_mm:
            deficit_ratio = (spec.seasonal_water_mm - available_water_mm) / max(1.0, spec.seasonal_water_mm)
            score -= min(40.0, deficit_ratio * 55.0)
            reasons.append(f"Water deficit vs {spec.seasonal_water_mm}mm demand")

        rot_bonus = 0.0
        if prev_spec:
            if prev_spec.family == spec.family:
                score -= 20.0
                reasons.append(f"Same botanical family ({spec.family}) pest carryover risk")
            elif prev_spec.category != "pulse" and spec.category == "pulse":
                rot_bonus = 10.0
                score = min(100.0, score + rot_bonus)
                reasons.append("Legume nitrogen-fixation rotation benefit")

        scored.append({
            "crop_key": spec.crop_key,
            "botanical_name": spec.botanical_name,
            "category": spec.category,
            "suitability_score": round(max(0.0, score), 2),
            "seasonal_water_mm": spec.seasonal_water_mm,
            "gdd_maturity": spec.gdd_maturity,
            "notes": reasons or ["Optimal pH, salinity, and seasonal water fit"],
        })

    scored.sort(key=lambda x: -x["suitability_score"])
    return scored[: max(1, int(top_k))]
