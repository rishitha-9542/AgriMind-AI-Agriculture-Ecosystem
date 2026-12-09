"""Pesticide MRL, Pre-Harvest Interval (PHI) & FRAC/IRAC Resistance Rotation Engine."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date, timedelta


@dataclass(frozen=True)
class CropProtectionMolecule:
    molecule_code: str
    formulation_name: str
    pesticide_class: str
    moa_group: str
    phi_days: int
    codex_eu_mrl_ppm: float
    pollinator_risk: str
    stewardship_guideline: str


CROP_PROTECTION_MATRIX: list[CropProtectionMolecule] = [
    CropProtectionMolecule(
        molecule_code='AZOXYSTROBIN',
        formulation_name='Azoxystrobin 23% SC',
        pesticide_class='fungicide',
        moa_group='FRAC-11 (QoI)',
        phi_days=7,
        codex_eu_mrl_ppm=2.0,
        pollinator_risk='low_bee',
        stewardship_guideline='Max 2 sequential sprays per season; rotate with FRAC-3 triazole',
    ),
    CropProtectionMolecule(
        molecule_code='TEBUCONAZOLE',
        formulation_name='Tebuconazole 25.9% EC',
        pesticide_class='fungicide',
        moa_group='FRAC-3 (DMI)',
        phi_days=14,
        codex_eu_mrl_ppm=0.5,
        pollinator_risk='moderate',
        stewardship_guideline='Systemic powdery mildew/rust control; observe strict PHI for table grapes',
    ),
    CropProtectionMolecule(
        molecule_code='MANCOZEB',
        formulation_name='Mancozeb 75% WP',
        pesticide_class='fungicide',
        moa_group='FRAC-M03 (Multi-site)',
        phi_days=15,
        codex_eu_mrl_ppm=3.0,
        pollinator_risk='low',
        stewardship_guideline='Zero resistance risk multi-site partner; EU ETU MRL restricted for export',
    ),
    CropProtectionMolecule(
        molecule_code='COPPER-OXY',
        formulation_name='Copper Oxychloride 50% WP',
        pesticide_class='bactericide',
        moa_group='FRAC-M01 (Inorganic)',
        phi_days=10,
        codex_eu_mrl_ppm=20.0,
        pollinator_risk='low',
        stewardship_guideline='Broad-spectrum citrus canker/blight bactericide; compatible with IPM',
    ),
    CropProtectionMolecule(
        molecule_code='CHLORANTRANILIPROLE',
        formulation_name='Chlorantraniliprole 18.5% SC',
        pesticide_class='insecticide',
        moa_group='IRAC-28 (Diamide)',
        phi_days=5,
        codex_eu_mrl_ppm=0.4,
        pollinator_risk='low_bee',
        stewardship_guideline='Highly selective lepidopteran stem-borer/pod-borer larvicide',
    ),
    CropProtectionMolecule(
        molecule_code='SPINOSAD',
        formulation_name='Spinosad 45% SC',
        pesticide_class='bio_insecticide',
        moa_group='IRAC-5 (Spinosyn)',
        phi_days=3,
        codex_eu_mrl_ppm=0.3,
        pollinator_risk='high_if_wet',
        stewardship_guideline='OMRI-compatible thrips/DBM control; spray late evening after bee foraging',
    ),
    CropProtectionMolecule(
        molecule_code='EMAMECTIN',
        formulation_name='Emamectin Benzoate 5% SG',
        pesticide_class='insecticide',
        moa_group='IRAC-6 (Avermectin)',
        phi_days=7,
        codex_eu_mrl_ppm=0.02,
        pollinator_risk='moderate',
        stewardship_guideline='Low-dose bollworm/fruit-borer control; avoid tank-mix with alkaline Bordeaux',
    ),
    CropProtectionMolecule(
        molecule_code='IMIDACLOPRID',
        formulation_name='Imidacloprid 17.8% SL',
        pesticide_class='insecticide',
        moa_group='IRAC-4A (Neonicotinoid)',
        phi_days=21,
        codex_eu_mrl_ppm=0.5,
        pollinator_risk='high_bee_toxic',
        stewardship_guideline='Restricted for flowering export crops; avoid during bloom',
    ),
    CropProtectionMolecule(
        molecule_code='THIAMETHOXAM',
        formulation_name='Thiamethoxam 25% WG',
        pesticide_class='insecticide',
        moa_group='IRAC-4A (Neonicotinoid)',
        phi_days=21,
        codex_eu_mrl_ppm=0.5,
        pollinator_risk='high_bee_toxic',
        stewardship_guideline='Sucking pest soil drench pre-flowering only; pollinator buffer required',
    ),
    CropProtectionMolecule(
        molecule_code='FLONICAMID',
        formulation_name='Flonicamid 50% WG',
        pesticide_class='insecticide',
        moa_group='IRAC-29 (Chordotonal)',
        phi_days=14,
        codex_eu_mrl_ppm=0.3,
        pollinator_risk='low_bee',
        stewardship_guideline='Selective aphid/whitefly/BPH anti-feedant preserving coccinellids',
    ),
    CropProtectionMolecule(
        molecule_code='BUPROFEZIN',
        formulation_name='Buprofezin 25% SC',
        pesticide_class='igr',
        moa_group='IRAC-16 (Chitin Inhib)',
        phi_days=15,
        codex_eu_mrl_ppm=0.2,
        pollinator_risk='low_bee',
        stewardship_guideline='Nymph-stage hopper/mealybug moulting disruptor safe for natural enemies',
    ),
    CropProtectionMolecule(
        molecule_code='SPIROMESIFEN',
        formulation_name='Spiromesifen 22.9% SC',
        pesticide_class='miticide',
        moa_group='IRAC-23 (Lipid Inhib)',
        phi_days=7,
        codex_eu_mrl_ppm=0.1,
        pollinator_risk='low_bee',
        stewardship_guideline='Red spider mite & whitefly egg/nymph killer for chilli & tomato',
    ),
    CropProtectionMolecule(
        molecule_code='ABAMECTIN',
        formulation_name='Abamectin 1.9% EC',
        pesticide_class='miticide',
        moa_group='IRAC-6 (Avermectin)',
        phi_days=7,
        codex_eu_mrl_ppm=0.05,
        pollinator_risk='moderate',
        stewardship_guideline='Two-spotted spider mite & leafminer translaminar miticide',
    ),
    CropProtectionMolecule(
        molecule_code='TRICHODERMA',
        formulation_name='Trichoderma viride 1% WP',
        pesticide_class='bio_fungicide',
        moa_group='BM02 (Biological)',
        phi_days=0,
        codex_eu_mrl_ppm=999.0,
        pollinator_risk='safe',
        stewardship_guideline='Zero PHI/MRL seed & root-drench antagonist against Fusarium/Rhizoctonia',
    ),
    CropProtectionMolecule(
        molecule_code='BEAUVERIA',
        formulation_name='Beauveria bassiana 1.15% WP',
        pesticide_class='bio_insecticide',
        moa_group='UNF (Entomopathogen)',
        phi_days=0,
        codex_eu_mrl_ppm=999.0,
        pollinator_risk='safe',
        stewardship_guideline='Zero-residue white muscardine fungus for whitefly, thrips & borers',
    ),
    CropProtectionMolecule(
        molecule_code='NEEM-AZAD',
        formulation_name='Azadirachtin 10000 ppm Neem Oil',
        pesticide_class='botanical',
        moa_group='IRAC-UN (Botanical)',
        phi_days=1,
        codex_eu_mrl_ppm=1.0,
        pollinator_risk='low_bee',
        stewardship_guideline='Anti-feedant & oviposition deterrent; export-safe residue profile',
    ),
    CropProtectionMolecule(
        molecule_code='BACILLUS-BT',
        formulation_name='Bacillus thuringiensis var. kurstaki',
        pesticide_class='bio_insecticide',
        moa_group='IRAC-11A (Microbial)',
        phi_days=0,
        codex_eu_mrl_ppm=999.0,
        pollinator_risk='safe',
        stewardship_guideline='Target-specific caterpillar gut toxin; spray at dusk to prevent UV breakdown',
    ),
    CropProtectionMolecule(
        molecule_code='SULPHUR-80',
        formulation_name='Wettable Sulphur 80% WDG',
        pesticide_class='fungicide_mite',
        moa_group='FRAC-M02 (Multi-site)',
        phi_days=3,
        codex_eu_mrl_ppm=50.0,
        pollinator_risk='safe',
        stewardship_guideline='Dual powdery mildew & mite suppressant; skip when air temp > 34 C',
    ),
    CropProtectionMolecule(
        molecule_code='METALAXYL-M',
        formulation_name='Metalaxyl-M 4% + Mancozeb 64%',
        pesticide_class='fungicide',
        moa_group='FRAC-4 + M03',
        phi_days=14,
        codex_eu_mrl_ppm=1.0,
        pollinator_risk='low',
        stewardship_guideline='Oomycete downy mildew & late blight systemic eradicant (max 2 sprays)',
    ),
    CropProtectionMolecule(
        molecule_code='CYMOXANIL',
        formulation_name='Cymoxanil 8% + Mancozeb 64%',
        pesticide_class='fungicide',
        moa_group='FRAC-27 + M03',
        phi_days=10,
        codex_eu_mrl_ppm=0.5,
        pollinator_risk='low',
        stewardship_guideline='Curative potato/grape downy mildew stop-spray within 48h of infection',
    ),
    CropProtectionMolecule(
        molecule_code='PENDIMETHALIN',
        formulation_name='Pendimethalin 30% EC',
        pesticide_class='herbicide',
        moa_group='HRAC-3 (Microtubule)',
        phi_days=60,
        codex_eu_mrl_ppm=0.05,
        pollinator_risk='low',
        stewardship_guideline='Pre-emergence within 48h after sowing in moist soil',
    ),
    CropProtectionMolecule(
        molecule_code='IMAZETHAPYR',
        formulation_name='Imazethapyr 10% SL',
        pesticide_class='herbicide',
        moa_group='HRAC-2 (ALS Inhib)',
        phi_days=45,
        codex_eu_mrl_ppm=0.1,
        pollinator_risk='low',
        stewardship_guideline='Early post-emergence (15-20 DAS) broad-spectrum weed control in soybean/pulses',
    ),
]


def evaluate_spray_safety(
    molecule_code: str,
    spray_date_iso: str,
    planned_harvest_iso: str,
    previous_moa_group: str | None = None,
    export_grade: bool = True,
) -> dict:
    """Verify Pre-Harvest Interval (PHI) harvest readiness, pollinator hazard, and MoA rotation compliance."""
    code_norm = molecule_code.strip().upper()
    mol = next((m for m in CROP_PROTECTION_MATRIX if m.molecule_code == code_norm), None)
    if mol is None:
        raise ValueError(f'Unknown molecule_code: {molecule_code}')
    s_date = date.fromisoformat(spray_date_iso)
    h_date = date.fromisoformat(planned_harvest_iso)
    earliest_safe = s_date + timedelta(days=mol.phi_days)
    phi_compliant = h_date >= earliest_safe
    rotation_ok = not (previous_moa_group and previous_moa_group.strip().lower() == mol.moa_group.lower())
    warnings: list[str] = []
    if not phi_compliant:
        warnings.append(f'Harvest {planned_harvest_iso} violates {mol.phi_days}-day PHI; wait until {earliest_safe.isoformat()}')
    if not rotation_ok:
        warnings.append(f'Consecutive spray uses identical MoA group {mol.moa_group}; rotate to prevent resistance.')
    if export_grade and 'high' in mol.pollinator_risk:
        warnings.append('High pollinator hazard; strictly avoid bloom-stage application.')
    return {
        **asdict(mol),
        'earliest_safe_harvest': earliest_safe.isoformat(),
        'phi_compliant': phi_compliant,
        'rotation_compliant': rotation_ok,
        'warnings': warnings,
    }
