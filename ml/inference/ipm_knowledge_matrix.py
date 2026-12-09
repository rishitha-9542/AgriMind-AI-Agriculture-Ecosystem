"""30-Species Integrated Pest & Disease Management (IPM) Compendium & Resistance Rotation Engine."""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class IpmTargetSpec:
    target_key: str
    scientific_name: str
    taxon_group: str
    host_crops: tuple[str, ...]
    biofix_temp_c: float
    generation_gdd: int
    economic_threshold: str
    biocontrol_agent: str
    botanical_or_cultural: str
    chemical_active: str
    moa_code: str
    phi_days: int


def _build_ipm_matrix() -> dict[str, IpmTargetSpec]:
    rows = [('fall_armyworm', 'Spodoptera frugiperda', 'lepidoptera', ['maize', 'sorghum', 'rice'], 10.9, 560, '2 larvae/10 plants', 'Trichogramma pretiosum', 'Azadirachtin 1500ppm', 'Spinetoram', 'IRAC-5', 7), ('pink_bollworm', 'Pectinophora gossypiella', 'lepidoptera', ['cotton'], 12.0, 610, '10% rosette flowers', 'Bracon lefroyi', 'Neem Seed Kernel Extract', 'Emamectin benzoate', 'IRAC-6', 10), ('american_bollworm', 'Helicoverpa armigera', 'lepidoptera', ['cotton', 'chickpea', 'tomato', 'pigeonpea'], 11.5, 580, '1 larva/plant', 'HaNPV 250 LE/ha', 'Bacillus thuringiensis', 'Chlorantraniliprole', 'IRAC-28', 14), ('rice_yellow_stem_borer', 'Scirpophaga incertulas', 'lepidoptera', ['rice'], 10.0, 640, '5% dead hearts', 'Trichogramma japonicum', 'Neem oil 3%', 'Cartap hydrochloride', 'IRAC-14', 21), ('rice_brown_planthopper', 'Nilaparvata lugens', 'hemiptera', ['rice'], 10.0, 420, '10 hoppers/hill', 'Mirid bug Cyrtorhinus', 'Beauveria bassiana', 'Pymetrozine', 'IRAC-9B', 14), ('whitefly', 'Bemisia tabaci', 'hemiptera', ['cotton', 'tomato', 'okra', 'brinjal'], 11.0, 340, '6 adults/leaf', 'Encarsia formosa', 'Verticillium lecanii', 'Spiromesifen', 'IRAC-23', 7), ('mustard_aphid', 'Lipaphis erysimi', 'hemiptera', ['mustard', 'cabbage', 'cauliflower'], 5.0, 220, '20 aphids/10cm shoot', 'Coccinella septempunctata', 'Neem soap', 'Flonicamid', 'IRAC-29', 14), ('thrips_tabaci', 'Thrips tabaci', 'thysanoptera', ['onion', 'garlic', 'chilli', 'cotton'], 11.5, 290, '30 thrips/plant', 'Orius insidiosus', 'Beauveria bassiana', 'Fipronil', 'IRAC-2B', 15), ('chilli_mite', 'Polyphagotarsonemus latus', 'acari', ['chilli', 'cotton', 'potato'], 12.0, 210, '5 mites/leaf curl', 'Amblyseius swirskii', 'Wettable sulphur', 'Abamectin', 'IRAC-6', 7), ('diamondback_moth', 'Plutella xylostella', 'lepidoptera', ['cabbage', 'cauliflower'], 7.5, 310, '2 larvae/head', 'Cotesia plutellae', 'Bt kurstaki', 'Indoxacarb', 'IRAC-22A', 7), ('shoot_fruit_borer', 'Leucinodes orbonalis', 'lepidoptera', ['brinjal'], 12.0, 490, '5% shoot damage', 'Trichogramma chilonis', 'Neem cake soil', 'Emamectin benzoate', 'IRAC-6', 5), ('tomato_leaf_miner', 'Tuta absoluta', 'lepidoptera', ['tomato', 'potato'], 8.0, 460, '2 mines/leaf', 'Nesidiocoris tenuis', 'Azadirachtin', 'Chlorantraniliprole', 'IRAC-28', 3), ('white_grub', 'Holotrichia consanguinea', 'coleoptera', ['groundnut', 'sugarcane', 'potato'], 12.0, 1200, '2 grubs/m2', 'Metarhizium anisopliae', 'Neem cake 250kg/ha', 'Clothianidin', 'IRAC-4A', 30), ('early_shoot_borer', 'Chilo infuscatellus', 'lepidoptera', ['sugarcane'], 11.0, 580, '15% dead hearts', 'Sturmiopsis inferens', 'Granulosis virus', 'Chlorantraniliprole', 'IRAC-28', 30), ('mango_hopper', 'Idioscopus nitidulus', 'hemiptera', ['mango'], 12.0, 350, '4 nymphs/panicle', 'Mallada boninensis', 'Metarhizium', 'Imidacloprid', 'IRAC-4A', 21), ('fruit_fly', 'Bactrocera dorsalis', 'diptera', ['mango', 'papaya', 'watermelon', 'muskmelon'], 10.0, 380, '5 flies/methyl eugenol trap', 'Diachasmimorpha', 'Protein bait + spinosad', 'Malathion bait', 'IRAC-1B', 7), ('late_blight', 'Phytophthora infestans', 'oomycete', ['potato', 'tomato'], 7.0, 120, 'Smith period 2 days RH>=88%', 'Trichoderma viride', 'Copper oxychloride', 'Mandipropamid', 'FRAC-40', 7), ('early_blight', 'Alternaria solani', 'fungus', ['tomato', 'potato'], 10.0, 150, '5% leaf spot area', 'Bacillus subtilis', 'Bordeaux 1%', 'Azoxystrobin', 'FRAC-11', 7), ('rice_blast', 'Magnaporthe oryzae', 'fungus', ['rice'], 11.0, 140, '5% leaf blast lesions', 'Pseudomonas fluorescens', 'Neem leaf extract', 'Tricyclazole', 'FRAC-16.1', 21), ('sheath_blight', 'Rhizoctonia solani', 'fungus', ['rice', 'maize', 'soybean'], 12.0, 160, '10% tiller infection', 'Trichoderma harzianum', 'Validamycin', 'Hexaconazole', 'FRAC-3', 21), ('wheat_yellow_rust', 'Puccinia striiformis', 'fungus', ['wheat', 'barley'], 3.0, 130, '1% pustule incidence', 'Resistant variety', 'Sulphur dust', 'Propiconazole', 'FRAC-3', 30), ('powdery_mildew', 'Erysiphe necator', 'fungus', ['grape', 'field_pea', 'cucumber', 'mango'], 10.0, 140, '3% berry/leaf infection', 'Ampelomyces quisqualis', 'Potassium bicarbonate', 'Myclobutanil', 'FRAC-3', 14), ('downy_mildew', 'Plasmopara viticola', 'oomycete', ['grape', 'cucumber', 'muskmelon'], 10.0, 110, 'Oil spot on 2% leaves', 'Trichoderma asperellum', 'Copper hydroxide', 'Metalaxyl-M + Mancozeb', 'FRAC-4+M03', 21), ('chickpea_wilt', 'Fusarium oxysporum', 'fungus', ['chickpea', 'pigeonpea', 'banana'], 10.0, 200, 'Soilborne >5% wilt', 'Trichoderma viride seed coat', 'Carbendazim seed treat', 'Thiophanate-methyl', 'FRAC-1', 30), ('soybean_rust', 'Phakopsora pachyrhizi', 'fungus', ['soybean'], 10.0, 175, '5% lower canopy pustules', 'Bacillus amyloliquefaciens', 'Sulphur WP', 'Tebuconazole', 'FRAC-3', 21), ('purple_blotch', 'Alternaria porri', 'fungus', ['onion', 'garlic'], 9.0, 160, '5% leaf blotch', 'Pseudomonas fluorescens', 'Copper oxychloride', 'Difenoconazole', 'FRAC-3', 14), ('tikka_leaf_spot', 'Cercospora arachidicola', 'fungus', ['groundnut'], 12.0, 180, '10% leaflet lesions', 'Trichoderma harzianum', 'Neem leaf decoction', 'Chlorothalonil', 'FRAC-M05', 14), ('bacterial_blight', 'Xanthomonas axonopodis', 'bacteria', ['pomegranate', 'rice', 'cotton'], 12.0, 160, '1% water-soaked lesion', 'Pseudomonas fluorescens', 'Bordeaux mixture', 'Streptocycline + Copper', 'FRAC-25', 21), ('anthracnose', 'Colletotrichum gloeosporioides', 'fungus', ['mango', 'chilli', 'grape', 'papaya'], 12.0, 145, '5% fruit/twig lesions', 'Bacillus subtilis', 'Hot water dip 52C', 'Carbendazim / Azoxystrobin', 'FRAC-11', 14), ('root_knot_nematode', 'Meloidogyne incognita', 'nematode', ['tomato', 'brinjal', 'okra', 'pomegranate'], 10.0, 480, '200 J2 / 200cc soil', 'Purpureocillium lilacinum', 'Marigold intercrop + Neem cake', 'Fluopyram', 'Nematicide-SDHI', 14)]
    out: dict[str, IpmTargetSpec] = {}
    for row in rows:
        key, sci, grp, hosts, t_bio, gdd, etl, bio, bot, chem, moa, phi = row
        out[key] = IpmTargetSpec(
            target_key=key,
            scientific_name=sci,
            taxon_group=grp,
            host_crops=tuple(hosts),
            biofix_temp_c=t_bio,
            generation_gdd=gdd,
            economic_threshold=etl,
            biocontrol_agent=bio,
            botanical_or_cultural=bot,
            chemical_active=chem,
            moa_code=moa,
            phi_days=phi,
        )
    return out


IPM_KNOWLEDGE_MATRIX: dict[str, IpmTargetSpec] = _build_ipm_matrix()


def lookup_crop_ipm_protocols(crop_key: str) -> list[dict]:
    """Return all registered pest/disease IPM profiles affecting a target crop."""
    c = crop_key.strip().lower()
    return [asdict(spec) for spec in IPM_KNOWLEDGE_MATRIX.values() if c in spec.host_crops]


def plan_resistance_safe_spray_sequence(
    crop_key: str,
    target_key: str,
    recent_moa_codes: list[str] | None = None,
    days_to_harvest: int = 30,
) -> dict:
    """Recommend IPM escalation ladder ensuring no back-to-back FRAC/IRAC MoA repeats and PHI compliance."""
    spec = IPM_KNOWLEDGE_MATRIX.get(target_key.strip().lower())
    if not spec:
        raise ValueError(f"Unknown IPM target '{target_key}'.")

    recent = {c.strip().upper() for c in (recent_moa_codes or [])}
    moa_repeat_blocked = spec.moa_code.upper() in recent
    phi_safe = int(days_to_harvest) >= spec.phi_days

    if not phi_safe:
        recommended_tier = "biocontrol_and_botanical_only_phi_window"
        action = f"{spec.biocontrol_agent} + {spec.botanical_or_cultural}"
    elif moa_repeat_blocked:
        recommended_tier = "rotate_moa_avoid_resistance"
        action = f"Rotate away from {spec.moa_code}; apply {spec.botanical_or_cultural} or alternate MoA group."
    else:
        recommended_tier = "ipm_tiered_intervention"
        action = f"Tier 1: {spec.biocontrol_agent}; Tier 2 (if ETL '{spec.economic_threshold}' exceeded): {spec.chemical_active} ({spec.moa_code})"

    return {
        "crop": crop_key,
        "target": asdict(spec),
        "moa_repeat_blocked": moa_repeat_blocked,
        "phi_compliant_for_chemical": phi_safe,
        "recommended_tier": recommended_tier,
        "prescription": action,
    }
