"""30-Commodity AGMARK/FSSAI Grading, HSN/GST & Export EU/Codex MRL Regulatory Catalog."""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class CommodityStandardSpec:
    commodity_key: str
    hsn_code: str
    gst_rate_pct: float
    max_moisture_pct: float
    max_foreign_matter_pct: float
    max_damaged_pct: float
    max_broken_pct: float
    eu_mrl_limits_ppm: dict[str, float]


def _build_commodities() -> dict[str, CommodityStandardSpec]:
    rows = [('wheat', '10019910', 0.0, 12.0, 1.0, 2.0, 3.0, {'chlorpyrifos': 0.05, 'deltamethrin': 2.0, 'propiconazole': 0.05}), ('basmati_rice', '10063020', 5.0, 13.0, 0.5, 1.0, 2.0, {'tricyclazole': 0.01, 'chlorpyrifos': 0.01, 'buprofezin': 0.05}), ('non_basmati_rice', '10063090', 0.0, 14.0, 1.0, 2.0, 4.0, {'tricyclazole': 0.1, 'chlorpyrifos': 0.05, 'hexaconazole': 0.02}), ('maize', '10059000', 0.0, 13.5, 1.0, 2.0, 3.0, {'chlorantraniliprole': 0.02, 'emamectin': 0.01, 'azoxystrobin': 0.05}), ('sorghum', '10079000', 0.0, 12.0, 1.0, 2.0, 3.0, {'chlorpyrifos': 0.05, 'imidacloprid': 0.05}), ('pearl_millet', '10082110', 0.0, 12.0, 1.0, 1.5, 2.5, {'chlorpyrifos': 0.05, 'mancozeb': 0.05}), ('chickpea', '07132000', 0.0, 12.0, 1.0, 2.0, 3.0, {'emamectin': 0.01, 'chlorantraniliprole': 0.05, 'carbendazim': 0.1}), ('pigeonpea', '07136000', 0.0, 12.0, 1.0, 2.0, 3.5, {'indoxacarb': 0.02, 'chlorantraniliprole': 0.05}), ('mungbean', '07133100', 0.0, 11.5, 0.8, 1.5, 2.5, {'imidacloprid': 0.05, 'acetamiprid': 0.05}), ('lentil', '07134000', 0.0, 12.0, 0.8, 1.5, 2.5, {'deltamethrin': 1.0, 'azoxystrobin': 0.15}), ('soybean', '12019000', 0.0, 11.5, 1.0, 2.0, 2.5, {'tebuconazole': 0.15, 'azoxystrobin': 0.5, 'chlorantraniliprole': 0.05}), ('groundnut', '12024210', 5.0, 8.0, 0.5, 1.5, 2.0, {'chlorothalonil': 0.1, 'tebuconazole': 0.05, 'aflatoxin_b1_ppb': 0.004}), ('mustard_seed', '12051000', 5.0, 8.5, 1.0, 2.0, 2.0, {'flonicamid': 0.05, 'imidacloprid': 0.05}), ('sesame_seed', '12074090', 5.0, 6.0, 0.5, 1.0, 1.0, {'ethylene_oxide': 0.02, 'chlorpyrifos': 0.01, 'imidacloprid': 0.05}), ('cotton_lint', '52010015', 5.0, 8.5, 1.5, 2.0, 0.0, {'acetamiprid': 0.05, 'emamectin': 0.02}), ('turmeric_finger', '09103020', 5.0, 10.0, 0.5, 1.5, 1.5, {'chlorpyrifos': 0.05, 'propiconazole': 0.05}), ('dry_chilli', '09042110', 5.0, 10.0, 1.0, 2.0, 2.0, {'ethion': 0.01, 'triazophos': 0.01, 'abamectin': 0.05, 'aflatoxin_ppb': 0.01}), ('cumin_seed', '09093129', 5.0, 9.0, 1.0, 1.5, 1.5, {'profenofos': 0.01, 'carbendazim': 0.1, 'azoxystrobin': 0.05}), ('coriander_seed', '09092110', 5.0, 9.5, 1.0, 1.5, 1.5, {'carbendazim': 0.1, 'imidacloprid': 0.05}), ('onion_fresh', '07031010', 0.0, 86.0, 0.5, 1.0, 2.0, {'difenoconazole': 0.5, 'mancozeb': 0.5, 'fipronil': 0.02}), ('garlic_bulb', '07032000', 0.0, 65.0, 0.5, 1.0, 2.0, {'difenoconazole': 0.2, 'azoxystrobin': 0.5}), ('potato_table', '07019000', 0.0, 80.0, 0.5, 1.5, 2.0, {'mandipropamid': 0.01, 'chlorpyrifos': 0.01, 'imidacloprid': 0.5}), ('tomato_fresh', '07020000', 0.0, 94.0, 0.2, 0.5, 1.0, {'azoxystrobin': 3.0, 'chlorantraniliprole': 0.6, 'abamectin': 0.09}), ('table_grapes', '08061000', 0.0, 82.0, 0.2, 0.5, 1.0, {'azoxystrobin': 3.0, 'myclobutanil': 1.5, 'chlorpyrifos': 0.01, 'ethephon': 1.0}), ('mango_alphonso', '08045020', 0.0, 84.0, 0.2, 0.5, 1.0, {'carbendazim': 0.5, 'imidacloprid': 0.2, 'azoxystrobin': 0.7}), ('banana_cavendish', '08039010', 0.0, 78.0, 0.2, 0.5, 1.0, {'thiabendazole': 5.0, 'azoxystrobin': 2.0}), ('pomegranate', '08109010', 0.0, 80.0, 0.2, 0.5, 1.0, {'fluopyram': 0.05, 'buprofezin': 0.05, 'azoxystrobin': 0.05}), ('coffee_arabica', '09011111', 5.0, 11.5, 0.5, 1.0, 1.5, {'chlorpyrifos': 0.05, 'propiconazole': 0.05}), ('black_pepper', '09041130', 5.0, 11.0, 0.5, 1.0, 1.0, {'profenofos': 0.05, 'quinalphos': 0.01}), ('cardamom_green', '09083110', 5.0, 10.5, 0.5, 1.0, 1.0, {'quinalphos': 0.01, 'chlorpyrifos': 0.01})]
    out: dict[str, CommodityStandardSpec] = {}
    for key, hsn, gst, moist, fm, dmg, brk, mrls in rows:
        out[key] = CommodityStandardSpec(
            commodity_key=key,
            hsn_code=hsn,
            gst_rate_pct=gst,
            max_moisture_pct=moist,
            max_foreign_matter_pct=fm,
            max_damaged_pct=dmg,
            max_broken_pct=brk,
            eu_mrl_limits_ppm=dict(mrls),
        )
    return out


COMMODITY_STANDARDS_CATALOG: dict[str, CommodityStandardSpec] = _build_commodities()


def grade_commodity_lot(
    commodity_key: str,
    moisture_pct: float,
    foreign_matter_pct: float,
    damaged_pct: float,
    broken_pct: float = 0.0,
) -> dict:
    """Assign AGMARK/FSSAI grade and compute moisture shrinkage deduction."""
    spec = COMMODITY_STANDARDS_CATALOG.get(commodity_key.strip().lower())
    if not spec:
        raise ValueError(f"Unknown commodity standard '{commodity_key}'.")

    m = float(moisture_pct)
    fm = float(foreign_matter_pct)
    d = float(damaged_pct)
    b = float(broken_pct)

    defects = []
    if m > spec.max_moisture_pct:
        defects.append(f"Moisture {m}% > max {spec.max_moisture_pct}%")
    if fm > spec.max_foreign_matter_pct:
        defects.append(f"Foreign matter {fm}% > max {spec.max_foreign_matter_pct}%")
    if d > spec.max_damaged_pct:
        defects.append(f"Damaged grains {d}% > max {spec.max_damaged_pct}%")
    if b > spec.max_broken_pct and spec.max_broken_pct > 0:
        defects.append(f"Broken {b}% > max {spec.max_broken_pct}%")

    if not defects and fm <= spec.max_foreign_matter_pct * 0.5 and d <= spec.max_damaged_pct * 0.5:
        grade = "Export Grade"
    elif not defects:
        grade = "Grade A"
    elif len(defects) == 1 and m <= spec.max_moisture_pct + 1.5:
        grade = "Grade B"
    else:
        grade = "Reject / Re-clean"

    moisture_excess = max(0.0, m - spec.max_moisture_pct)
    weight_deduction_pct = round(moisture_excess * 1.15 + max(0.0, fm - spec.max_foreign_matter_pct), 2)

    return {
        "commodity": asdict(spec),
        "assigned_grade": grade,
        "defects": defects,
        "recommended_weight_deduction_pct": weight_deduction_pct,
        "export_eligible": grade in ("Export Grade", "Grade A"),
    }


def evaluate_export_mrl_against_standard(commodity_key: str, detected_residues_ppm: dict[str, float]) -> dict:
    """Validate lab-detected residues against commodity EU/Codex MRL limits."""
    spec = COMMODITY_STANDARDS_CATALOG.get(commodity_key.strip().lower())
    if not spec:
        raise ValueError(f"Unknown commodity standard '{commodity_key}'.")
    findings = []
    passed = True
    for chem, ppm in detected_residues_ppm.items():
        lim = spec.eu_mrl_limits_ppm.get(chem.strip().lower(), 0.01)  # default EU LoQ 0.01 ppm
        ok = float(ppm) <= lim
        if not ok:
            passed = False
        findings.append({
            "analyte": chem,
            "detected_ppm": float(ppm),
            "limit_ppm": lim,
            "passed": ok,
        })
    return {"commodity": commodity_key, "export_mrl_passed": passed, "findings": findings}
